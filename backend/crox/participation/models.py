from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class TrustLevel(StrEnum):
    NEW = "new"
    STANDARD = "standard"
    TRUSTED = "trusted"
    RESTRICTED = "restricted"


class ActionCategory(StrEnum):
    COMMENT = "comment"
    ISSUE_REQUEST = "issue_request"
    EVIDENCE = "evidence"
    REPORT = "report"
    SUPPORT = "support"


class AllowanceMode(StrEnum):
    DISABLED = "disabled"
    OBSERVE = "observe"
    ENFORCE = "enforce"


class PolicyVersionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    RETIRED = "retired"


class LedgerEntryType(StrEnum):
    OPENING = "opening"
    REPLENISH = "replenish"
    CONSUME = "consume"
    GRANT = "grant"
    GRANT_EXPIRE = "grant_expire"
    GRANT_REVOKE = "grant_revoke"
    RESTRICT = "restrict"
    RESTRICTION_END = "restriction_end"
    REVERSE = "reverse"
    POLICY_ADJUSTMENT = "policy_adjustment"


class LedgerSourceType(StrEnum):
    BASE = "base"
    GRANT = "grant"
    RESTRICTION = "restriction"
    ADMINISTRATIVE = "administrative"


class ParticipationPolicyVersion(Base):
    __tablename__ = "participation_policy_versions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    version: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    status: Mapped[PolicyVersionStatus] = mapped_column(String(20), index=True)
    effective_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True
    )
    approved_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True
    )
    change_reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ParticipationAllowancePolicy(Base):
    __tablename__ = "participation_allowance_policies"
    __table_args__ = (
        UniqueConstraint(
            "policy_version_id",
            "trust_level",
            "action_category",
            name="uq_participation_policy_level_action",
        ),
        CheckConstraint("capacity_units >= 0", name="ck_participation_policy_capacity"),
        CheckConstraint("refill_units >= 0", name="ck_participation_policy_refill"),
        CheckConstraint("refill_period_seconds > 0", name="ck_participation_policy_period"),
        CheckConstraint("action_cost_units >= 0", name="ck_participation_policy_cost"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    policy_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("participation_policy_versions.id"), index=True
    )
    trust_level: Mapped[TrustLevel] = mapped_column(String(20), index=True)
    action_category: Mapped[ActionCategory] = mapped_column(String(40), index=True)
    mode: Mapped[AllowanceMode] = mapped_column(String(20))
    capacity_units: Mapped[int] = mapped_column(Integer)
    refill_units: Mapped[int] = mapped_column(Integer)
    refill_period_seconds: Mapped[int] = mapped_column(Integer)
    action_cost_units: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ParticipationProfile(Base):
    __tablename__ = "participation_profiles"

    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), primary_key=True)
    trust_level: Mapped[TrustLevel] = mapped_column(String(20), index=True)
    prior_trust_level: Mapped[TrustLevel | None] = mapped_column(String(20), nullable=True)
    trust_level_effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    restriction_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    policy_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("participation_policy_versions.id"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )


class ParticipationAccount(Base):
    __tablename__ = "participation_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "action_category", name="uq_participation_account_user_action"),
        CheckConstraint("base_balance_units >= 0", name="ck_participation_account_balance"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    action_category: Mapped[ActionCategory] = mapped_column(String(40), index=True)
    base_balance_units: Mapped[int] = mapped_column(Integer)
    replenished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    policy_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("participation_policy_versions.id"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC)
    )


class LedgerEntry(Base):
    __tablename__ = "participation_ledger_entries"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "action_category", "idempotency_key",
            name="uq_participation_ledger_idempotency",
        ),
        CheckConstraint("balance_after_units >= 0", name="ck_participation_ledger_balance"),
        Index(
            "ix_participation_ledger_user_action_created",
            "user_id",
            "action_category",
            "created_at",
        ),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    action_category: Mapped[ActionCategory] = mapped_column(String(40), index=True)
    entry_type: Mapped[LedgerEntryType] = mapped_column(String(40), index=True)
    amount_units: Mapped[int] = mapped_column(Integer)
    source_type: Mapped[LedgerSourceType] = mapped_column(String(30))
    source_id: Mapped[str | None] = mapped_column(String, nullable=True)
    scope_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    scope_id: Mapped[str | None] = mapped_column(String, nullable=True)
    policy_version_id: Mapped[str] = mapped_column(
        String, ForeignKey("participation_policy_versions.id"), index=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(100), nullable=True)
    domain_reference_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    domain_reference_id: Mapped[str | None] = mapped_column(String, nullable=True)
    actor_user_id: Mapped[str | None] = mapped_column(String, ForeignKey("users.id"), nullable=True)
    reason_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    reason_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    reverses_entry_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("participation_ledger_entries.id"), nullable=True
    )
    balance_after_units: Mapped[int] = mapped_column(Integer)
    correlation_id: Mapped[str] = mapped_column(String, index=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )