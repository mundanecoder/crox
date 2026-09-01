from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from crox.participation.models import ActionCategory, AllowanceMode, TrustLevel


@dataclass(frozen=True, slots=True)
class AllowancePolicy:
    version: str
    trust_level: TrustLevel
    action_category: ActionCategory
    mode: AllowanceMode
    capacity_units: int
    refill_units: int
    refill_period_seconds: int
    action_cost_units: int

    def __post_init__(self) -> None:
        if self.capacity_units < 0:
            raise ValueError("capacity_units must be non-negative")
        if self.refill_units < 0:
            raise ValueError("refill_units must be non-negative")
        if self.refill_period_seconds <= 0:
            raise ValueError("refill_period_seconds must be positive")
        if self.action_cost_units < 0:
            raise ValueError("action_cost_units must be non-negative")
        if self.mode is AllowanceMode.ENFORCE and self.action_cost_units == 0:
            raise ValueError("enforced policy action_cost_units must be positive")


@dataclass(frozen=True, slots=True)
class AllowanceQuote:
    available_units: int
    earned_units: int
    replenished_at: datetime
    next_whole_credit_at: datetime | None


class ParticipationPolicy:
    def quote(
        self,
        *,
        policy: AllowancePolicy,
        base_balance_units: int,
        replenished_at: datetime,
        now: datetime,
    ) -> AllowanceQuote:
        replenished_at = _as_utc(replenished_at)
        now = _as_utc(now)
        elapsed = now - replenished_at
        elapsed_microseconds = max(
            0,
            elapsed.days * 86_400_000_000
            + elapsed.seconds * 1_000_000
            + elapsed.microseconds,
        )
        earned = (
            elapsed_microseconds * policy.refill_units
            // (policy.refill_period_seconds * 1_000_000)
        )
        available = min(policy.capacity_units, base_balance_units + earned)

        if available >= policy.capacity_units:
            materialized_at = now
            next_at = None
        elif earned:
            represented_microseconds = (
                earned * policy.refill_period_seconds * 1_000_000 // policy.refill_units
            )
            materialized_at = replenished_at + timedelta(microseconds=represented_microseconds)
            next_at = _next_whole_credit_at(policy, available, materialized_at)
        else:
            materialized_at = replenished_at
            next_at = _next_whole_credit_at(policy, available, materialized_at)

        return AllowanceQuote(
            available_units=available,
            earned_units=max(0, available - base_balance_units),
            replenished_at=materialized_at,
            next_whole_credit_at=next_at,
        )


def _next_whole_credit_at(
    policy: AllowancePolicy, available_units: int, replenished_at: datetime
) -> datetime | None:
    if policy.refill_units == 0 or available_units >= policy.capacity_units:
        return None
    target = min(policy.capacity_units, ((available_units // 1_000) + 1) * 1_000)
    needed = target - available_units
    microseconds = (
        needed * policy.refill_period_seconds * 1_000_000 + policy.refill_units - 1
    ) // policy.refill_units
    return replenished_at + timedelta(microseconds=microseconds)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)