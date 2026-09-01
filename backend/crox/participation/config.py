from crox.participation.models import ActionCategory, AllowanceMode, TrustLevel
from crox.participation.policy import AllowancePolicy


CURRENT_POLICY_VERSION = "uat-2026-09-v2"

COMMENT_POLICIES = {
    TrustLevel.NEW: AllowancePolicy(
        version=CURRENT_POLICY_VERSION,
        trust_level=TrustLevel.NEW,
        action_category=ActionCategory.COMMENT,
        mode=AllowanceMode.OBSERVE,
        capacity_units=24_000,
        refill_units=24_000,
        refill_period_seconds=86_400,
        action_cost_units=1_000,
    ),
    TrustLevel.STANDARD: AllowancePolicy(
        version=CURRENT_POLICY_VERSION,
        trust_level=TrustLevel.STANDARD,
        action_category=ActionCategory.COMMENT,
        mode=AllowanceMode.OBSERVE,
        capacity_units=24_000,
        refill_units=24_000,
        refill_period_seconds=86_400,
        action_cost_units=1_000,
    ),
    TrustLevel.TRUSTED: AllowancePolicy(
        version=CURRENT_POLICY_VERSION,
        trust_level=TrustLevel.TRUSTED,
        action_category=ActionCategory.COMMENT,
        mode=AllowanceMode.OBSERVE,
        capacity_units=24_000,
        refill_units=24_000,
        refill_period_seconds=86_400,
        action_cost_units=1_000,
    ),
    TrustLevel.RESTRICTED: AllowancePolicy(
        version=CURRENT_POLICY_VERSION,
        trust_level=TrustLevel.RESTRICTED,
        action_category=ActionCategory.COMMENT,
        mode=AllowanceMode.OBSERVE,
        capacity_units=1_000,
        refill_units=1_000,
        refill_period_seconds=86_400,
        action_cost_units=1_000,
    ),
}