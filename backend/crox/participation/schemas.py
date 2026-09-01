from datetime import datetime

from pydantic import BaseModel, ConfigDict

from crox.participation.models import (
    ActionCategory,
    AllowanceMode,
    LedgerEntryType,
    TrustLevel,
)


class AllowanceView(BaseModel):
    category: ActionCategory
    label: str
    mode: AllowanceMode
    available_units: int
    available_credits: float
    base_capacity_units: int
    refill_units: int
    refill_period_seconds: int
    action_cost_units: int
    next_whole_credit_at: datetime | None


class ParticipationSummary(BaseModel):
    trust_level: TrustLevel
    policy_version: str
    allowances: list[AllowanceView]
    server_time: datetime


class LedgerEntryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action_category: ActionCategory
    entry_type: LedgerEntryType
    amount_units: int
    balance_after_units: int
    description: str
    domain_reference_type: str | None
    domain_reference_id: str | None
    created_at: datetime


class LedgerPage(BaseModel):
    items: list[LedgerEntryView]
    next_cursor: str | None