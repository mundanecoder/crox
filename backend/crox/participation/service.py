from base64 import urlsafe_b64decode, urlsafe_b64encode
from binascii import Error as Base64Error
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from crox.participation.config import COMMENT_POLICIES, CURRENT_POLICY_VERSION
from crox.participation.models import (
    ActionCategory,
    AllowanceMode,
    LedgerEntry,
    LedgerEntryType,
    LedgerSourceType,
    ParticipationAccount,
    ParticipationAllowancePolicy,
    ParticipationPolicyVersion,
    ParticipationProfile,
    PolicyVersionStatus,
    TrustLevel,
)
from crox.participation.policy import AllowancePolicy, ParticipationPolicy
from crox.participation.repository import ParticipationRepository
from crox.participation.schemas import (
    AllowanceView,
    LedgerEntryView,
    LedgerPage,
    ParticipationSummary,
)


@dataclass(frozen=True, slots=True)
class CommentAllowanceResult:
    mode: AllowanceMode
    charged_units: int
    remaining_units: int
    correlation_id: str
    ledger_entry_id: str


class InsufficientCommentAllowance(Exception):
    pass


class ParticipationService:
    def __init__(self, db: Session) -> None:
        self._repository = ParticipationRepository(db)
        self._policy = ParticipationPolicy()

    def ensure_policy_catalog(self) -> None:
        version = self._ensure_policy_version()
        for configured in COMMENT_POLICIES.values():
            stored = self._repository.get_allowance_policy(
                policy_version_id=version.id,
                trust_level=configured.trust_level,
                action_category=configured.action_category,
            )
            if stored is None:
                stored = ParticipationAllowancePolicy(
                    policy_version_id=version.id,
                    trust_level=configured.trust_level,
                    action_category=configured.action_category,
                    mode=configured.mode,
                    capacity_units=configured.capacity_units,
                    refill_units=configured.refill_units,
                    refill_period_seconds=configured.refill_period_seconds,
                    action_cost_units=configured.action_cost_units,
                )
                if not self._repository.add_allowance_policy(stored):
                    stored = self._repository.get_allowance_policy(
                        policy_version_id=version.id,
                        trust_level=configured.trust_level,
                        action_category=configured.action_category,
                    )
                    if stored is None:
                        raise RuntimeError("allowance policy could not be initialized")

    def get_my_summary(self, *, user_id: str, now: datetime | None = None) -> ParticipationSummary:
        now = _as_utc(now or datetime.now(UTC))
        profile, account, policy = self._ensure_comment_account(user_id=user_id, now=now)
        account = self._repository.get_account_for_update(user_id, ActionCategory.COMMENT)
        if account is None:
            raise RuntimeError("participation account could not be locked")
        quote = self._policy.quote(
            policy=policy,
            base_balance_units=account.base_balance_units,
            replenished_at=account.replenished_at,
            now=now,
        )
        if quote.earned_units:
            account.base_balance_units = quote.available_units
            account.replenished_at = quote.replenished_at
            self._repository.append_ledger(
                LedgerEntry(
                    user_id=user_id,
                    action_category=ActionCategory.COMMENT,
                    entry_type=LedgerEntryType.REPLENISH,
                    amount_units=quote.earned_units,
                    source_type=LedgerSourceType.BASE,
                    policy_version_id=account.policy_version_id,
                    balance_after_units=quote.available_units,
                    correlation_id=str(uuid4()),
                    metadata_json={},
                    created_at=now,
                )
            )
        elif quote.replenished_at != _as_utc(account.replenished_at):
            account.replenished_at = quote.replenished_at

        return ParticipationSummary(
            trust_level=profile.trust_level,
            policy_version=policy.version,
            allowances=[
                AllowanceView(
                    category=ActionCategory.COMMENT,
                    label="Comment allowance",
                    mode=policy.mode,
                    available_units=quote.available_units,
                    available_credits=quote.available_units / 1_000,
                    base_capacity_units=policy.capacity_units,
                    refill_units=policy.refill_units,
                    refill_period_seconds=policy.refill_period_seconds,
                    action_cost_units=policy.action_cost_units,
                    next_whole_credit_at=quote.next_whole_credit_at,
                )
            ],
            server_time=now,
        )

    def record_comment_action(
        self,
        *,
        user_id: str,
        comment_id: str,
        idempotency_key: str,
        now: datetime | None = None,
    ) -> CommentAllowanceResult:
        now = _as_utc(now or datetime.now(UTC))
        existing = self._repository.get_ledger_by_idempotency_key(
            user_id=user_id,
            action_category=ActionCategory.COMMENT,
            idempotency_key=idempotency_key,
        )
        if existing is not None:
            return self._comment_result(existing)

        _, account, policy = self._ensure_comment_account(user_id=user_id, now=now)
        account = self._repository.get_account_for_update(user_id, ActionCategory.COMMENT)
        if account is None:
            raise RuntimeError("participation account could not be locked")
        quote = self._policy.quote(
            policy=policy,
            base_balance_units=account.base_balance_units,
            replenished_at=account.replenished_at,
            now=now,
        )
        if quote.earned_units:
            self._repository.append_ledger(
                LedgerEntry(
                    user_id=user_id,
                    action_category=ActionCategory.COMMENT,
                    entry_type=LedgerEntryType.REPLENISH,
                    amount_units=quote.earned_units,
                    source_type=LedgerSourceType.BASE,
                    policy_version_id=account.policy_version_id,
                    balance_after_units=quote.available_units,
                    correlation_id=str(uuid4()),
                    metadata_json={},
                    created_at=now,
                )
            )
        account.base_balance_units = quote.available_units
        account.replenished_at = quote.replenished_at

        sufficient = quote.available_units >= policy.action_cost_units
        if not sufficient and policy.mode is AllowanceMode.ENFORCE:
            raise InsufficientCommentAllowance

        charged_units = policy.action_cost_units if sufficient else 0
        account.base_balance_units -= charged_units
        correlation_id = str(uuid4())
        entry = LedgerEntry(
            user_id=user_id,
            action_category=ActionCategory.COMMENT,
            entry_type=LedgerEntryType.CONSUME,
            amount_units=-charged_units,
            source_type=LedgerSourceType.BASE,
            policy_version_id=account.policy_version_id,
            idempotency_key=idempotency_key,
            domain_reference_type="issue_comment",
            domain_reference_id=comment_id,
            actor_user_id=user_id,
            reason_category="comment_created" if sufficient else "observe_shortfall",
            balance_after_units=account.base_balance_units,
            correlation_id=correlation_id,
            metadata_json={
                "mode": policy.mode.value,
                "required_units": policy.action_cost_units,
                "available_units": quote.available_units,
                "sufficient": sufficient,
            },
            created_at=now,
        )
        self._repository.append_ledger(entry)
        return CommentAllowanceResult(
            mode=policy.mode,
            charged_units=charged_units,
            remaining_units=account.base_balance_units,
            correlation_id=correlation_id,
            ledger_entry_id=entry.id,
        )

    def get_comment_action_result(
        self, *, user_id: str, idempotency_key: str
    ) -> CommentAllowanceResult:
        entry = self._repository.get_ledger_by_idempotency_key(
            user_id=user_id,
            action_category=ActionCategory.COMMENT,
            idempotency_key=idempotency_key,
        )
        if entry is None:
            raise RuntimeError("comment allowance result is missing")
        return self._comment_result(entry)

    def _comment_result(self, entry: LedgerEntry) -> CommentAllowanceResult:
        charged_units = max(0, -entry.amount_units)
        return CommentAllowanceResult(
            mode=AllowanceMode(entry.metadata_json["mode"]),
            charged_units=charged_units,
            remaining_units=entry.balance_after_units,
            correlation_id=entry.correlation_id,
            ledger_entry_id=entry.id,
        )

    def list_my_history(
        self,
        *,
        user_id: str,
        action_category: ActionCategory | None,
        cursor: str | None,
        start_at: datetime | None,
        end_at: datetime | None,
        limit: int,
        now: datetime | None = None,
    ) -> LedgerPage:
        self.get_my_summary(user_id=user_id, now=now)
        entries = self._repository.list_ledger(
            user_id=user_id,
            action_category=action_category,
            cursor=_decode_cursor(cursor) if cursor else None,
            start_at=start_at,
            end_at=end_at,
            limit=limit + 1,
        )
        has_more = len(entries) > limit
        entries = entries[:limit]
        return LedgerPage(
            items=[
                LedgerEntryView(
                    id=entry.id,
                    action_category=entry.action_category,
                    entry_type=entry.entry_type,
                    amount_units=entry.amount_units,
                    balance_after_units=entry.balance_after_units,
                    description=_description(entry.entry_type),
                    domain_reference_type=entry.domain_reference_type,
                    domain_reference_id=entry.domain_reference_id,
                    created_at=entry.created_at,
                )
                for entry in entries
            ],
            next_cursor=_encode_cursor(entries[-1]) if has_more and entries else None,
        )

    def _ensure_comment_account(
        self, *, user_id: str, now: datetime
    ) -> tuple[ParticipationProfile, ParticipationAccount, AllowancePolicy]:
        self.ensure_policy_catalog()
        version = self._ensure_policy_version()

        profile = self._repository.get_profile(user_id)
        if profile is None:
            profile = ParticipationProfile(
                user_id=user_id,
                trust_level=TrustLevel.NEW,
                trust_level_effective_at=now,
                policy_version_id=version.id,
            )
            if not self._repository.add_profile(profile):
                profile = self._repository.get_profile(user_id)
                if profile is None:
                    raise RuntimeError("participation profile could not be initialized")

        configured = COMMENT_POLICIES[TrustLevel(profile.trust_level)]
        stored = self._repository.get_allowance_policy(
            policy_version_id=version.id,
            trust_level=TrustLevel(profile.trust_level),
            action_category=ActionCategory.COMMENT,
        )
        if stored is None:
            stored = ParticipationAllowancePolicy(
                policy_version_id=version.id,
                trust_level=configured.trust_level,
                action_category=configured.action_category,
                mode=configured.mode,
                capacity_units=configured.capacity_units,
                refill_units=configured.refill_units,
                refill_period_seconds=configured.refill_period_seconds,
                action_cost_units=configured.action_cost_units,
            )
            if not self._repository.add_allowance_policy(stored):
                stored = self._repository.get_allowance_policy(
                    policy_version_id=version.id,
                    trust_level=profile.trust_level,
                    action_category=ActionCategory.COMMENT,
                )
                if stored is None:
                    raise RuntimeError("allowance policy could not be initialized")

        policy = AllowancePolicy(
            version=version.version,
            trust_level=TrustLevel(stored.trust_level),
            action_category=ActionCategory(stored.action_category),
            mode=AllowanceMode(stored.mode),
            capacity_units=stored.capacity_units,
            refill_units=stored.refill_units,
            refill_period_seconds=stored.refill_period_seconds,
            action_cost_units=stored.action_cost_units,
        )
        account = self._repository.get_account(user_id, ActionCategory.COMMENT)
        if account is None:
            account = ParticipationAccount(
                user_id=user_id,
                action_category=ActionCategory.COMMENT,
                base_balance_units=policy.capacity_units,
                replenished_at=now,
                policy_version_id=version.id,
            )
            if self._repository.add_account(account):
                self._repository.append_ledger(
                    LedgerEntry(
                        user_id=user_id,
                        action_category=ActionCategory.COMMENT,
                        entry_type=LedgerEntryType.OPENING,
                        amount_units=policy.capacity_units,
                        source_type=LedgerSourceType.BASE,
                        policy_version_id=version.id,
                        balance_after_units=policy.capacity_units,
                        correlation_id=str(uuid4()),
                        metadata_json={},
                        created_at=now,
                    )
                )
            else:
                account = self._repository.get_account(user_id, ActionCategory.COMMENT)
                if account is None:
                    raise RuntimeError("participation account could not be initialized")
        elif account.policy_version_id != version.id:
            raise RuntimeError(
                "participation account requires an explicit policy-version transition"
            )
        if profile.policy_version_id != version.id:
            raise RuntimeError(
                "participation profile requires an explicit policy-version transition"
            )
        return profile, account, policy

    def _ensure_policy_version(self) -> ParticipationPolicyVersion:
        version = self._repository.get_policy_version(CURRENT_POLICY_VERSION)
        if version is not None:
            return version

        version = ParticipationPolicyVersion(
            version=CURRENT_POLICY_VERSION,
            status=PolicyVersionStatus.DRAFT,
            change_reason="Current private-UAT Civic credits policy.",
        )
        if self._repository.add_policy_version(version):
            return version

        version = self._repository.get_policy_version(CURRENT_POLICY_VERSION)
        if version is None:
            raise RuntimeError("participation policy version could not be initialized")
        return version


def _description(entry_type: LedgerEntryType) -> str:
    return {
        LedgerEntryType.OPENING: "Comment allowance opened",
        LedgerEntryType.REPLENISH: "Comment allowance replenished",
    }.get(LedgerEntryType(entry_type), "Comment allowance updated")


def _encode_cursor(entry: LedgerEntry) -> str:
    value = f"{_as_utc(entry.created_at).isoformat()}|{entry.id}"
    return urlsafe_b64encode(value.encode()).decode().rstrip("=")


def _decode_cursor(cursor: str) -> tuple[datetime, str]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        timestamp, entry_id = urlsafe_b64decode(padded).decode().split("|", 1)
        if not entry_id:
            raise ValueError
        return _as_utc(datetime.fromisoformat(timestamp)), entry_id
    except (Base64Error, UnicodeDecodeError, ValueError) as error:
        raise ValueError("Invalid participation ledger cursor.") from error


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
