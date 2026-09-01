from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crox.participation.models import (
    ActionCategory,
    LedgerEntry,
    ParticipationAccount,
    ParticipationAllowancePolicy,
    ParticipationPolicyVersion,
    ParticipationProfile,
    TrustLevel,
)


class ParticipationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_profile(self, user_id: str) -> ParticipationProfile | None:
        return self._db.get(ParticipationProfile, user_id)

    def add_profile(self, profile: ParticipationProfile) -> bool:
        return self._add_uniquely(profile)

    def get_account(
        self, user_id: str, action_category: ActionCategory
    ) -> ParticipationAccount | None:
        return self._db.scalar(
            select(ParticipationAccount).where(
                ParticipationAccount.user_id == user_id,
                ParticipationAccount.action_category == action_category,
            )
        )

    def get_account_for_update(
        self, user_id: str, action_category: ActionCategory
    ) -> ParticipationAccount | None:
        return self._db.scalar(
            select(ParticipationAccount)
            .where(
                ParticipationAccount.user_id == user_id,
                ParticipationAccount.action_category == action_category,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def add_account(self, account: ParticipationAccount) -> bool:
        try:
            with self._db.begin_nested():
                self._db.add(account)
                self._db.flush()
            return True
        except IntegrityError:
            return False

    def get_policy_version(self, version: str) -> ParticipationPolicyVersion | None:
        return self._db.scalar(
            select(ParticipationPolicyVersion).where(
                ParticipationPolicyVersion.version == version
            )
        )

    def add_policy_version(self, version: ParticipationPolicyVersion) -> bool:
        return self._add_uniquely(version)

    def get_allowance_policy(
        self,
        *,
        policy_version_id: str,
        trust_level: TrustLevel,
        action_category: ActionCategory,
    ) -> ParticipationAllowancePolicy | None:
        return self._db.scalar(
            select(ParticipationAllowancePolicy).where(
                ParticipationAllowancePolicy.policy_version_id == policy_version_id,
                ParticipationAllowancePolicy.trust_level == trust_level,
                ParticipationAllowancePolicy.action_category == action_category,
            )
        )

    def add_allowance_policy(self, policy: ParticipationAllowancePolicy) -> bool:
        return self._add_uniquely(policy)

    def _add_uniquely(
        self,
        row: ParticipationProfile
        | ParticipationPolicyVersion
        | ParticipationAllowancePolicy,
    ) -> bool:
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return True
        except IntegrityError:
            return False

    def append_ledger(self, entry: LedgerEntry) -> None:
        self._db.add(entry)
        self._db.flush()

    def get_ledger_by_idempotency_key(
        self,
        *,
        user_id: str,
        action_category: ActionCategory,
        idempotency_key: str,
    ) -> LedgerEntry | None:
        return self._db.scalar(
            select(LedgerEntry).where(
                LedgerEntry.user_id == user_id,
                LedgerEntry.action_category == action_category,
                LedgerEntry.idempotency_key == idempotency_key,
            )
        )

    def list_ledger(
        self,
        *,
        user_id: str,
        action_category: ActionCategory | None,
        cursor: tuple[datetime, str] | None,
        start_at: datetime | None,
        end_at: datetime | None,
        limit: int,
    ) -> list[LedgerEntry]:
        query = select(LedgerEntry).where(LedgerEntry.user_id == user_id)
        if action_category is not None:
            query = query.where(LedgerEntry.action_category == action_category)
        if cursor is not None:
            cursor_time, cursor_id = cursor
            query = query.where(
                or_(
                    LedgerEntry.created_at < cursor_time,
                    and_(
                        LedgerEntry.created_at == cursor_time,
                        LedgerEntry.id < cursor_id,
                    ),
                )
            )
        if start_at is not None:
            query = query.where(LedgerEntry.created_at >= start_at)
        if end_at is not None:
            query = query.where(LedgerEntry.created_at <= end_at)
        return list(
            self._db.scalars(
                query.order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc()).limit(limit)
            )
        )