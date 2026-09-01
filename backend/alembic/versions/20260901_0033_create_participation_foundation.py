"""create participation foundation

Revision ID: 20260901_0033
Revises: 20260901_0032
Create Date: 2026-09-01 12:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0033"
down_revision: str | Sequence[str] | None = "20260901_0032"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "participation_policy_versions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("version", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.String(), nullable=True),
        sa.Column("approved_by_user_id", sa.String(), nullable=True),
        sa.Column("change_reason", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("version"),
    )
    op.create_index("ix_participation_policy_versions_version", "participation_policy_versions", ["version"], unique=True)
    op.create_index("ix_participation_policy_versions_status", "participation_policy_versions", ["status"])

    op.create_table(
        "participation_allowance_policies",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("policy_version_id", sa.String(), nullable=False),
        sa.Column("trust_level", sa.String(length=20), nullable=False),
        sa.Column("action_category", sa.String(length=40), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("capacity_units", sa.Integer(), nullable=False),
        sa.Column("refill_units", sa.Integer(), nullable=False),
        sa.Column("refill_period_seconds", sa.Integer(), nullable=False),
        sa.Column("action_cost_units", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("capacity_units >= 0", name="ck_participation_policy_capacity"),
        sa.CheckConstraint("refill_units >= 0", name="ck_participation_policy_refill"),
        sa.CheckConstraint("refill_period_seconds > 0", name="ck_participation_policy_period"),
        sa.CheckConstraint("action_cost_units >= 0", name="ck_participation_policy_cost"),
        sa.ForeignKeyConstraint(["policy_version_id"], ["participation_policy_versions.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("policy_version_id", "trust_level", "action_category", name="uq_participation_policy_level_action"),
    )
    for column in ("policy_version_id", "trust_level", "action_category"):
        op.create_index(f"ix_participation_allowance_policies_{column}", "participation_allowance_policies", [column])

    op.create_table(
        "participation_profiles",
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("trust_level", sa.String(length=20), nullable=False),
        sa.Column("prior_trust_level", sa.String(length=20), nullable=True),
        sa.Column("trust_level_effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("restriction_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("policy_version_id", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["policy_version_id"], ["participation_policy_versions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_index("ix_participation_profiles_trust_level", "participation_profiles", ["trust_level"])
    op.create_index("ix_participation_profiles_policy_version_id", "participation_profiles", ["policy_version_id"])

    op.create_table(
        "participation_accounts",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("action_category", sa.String(length=40), nullable=False),
        sa.Column("base_balance_units", sa.Integer(), nullable=False),
        sa.Column("replenished_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("policy_version_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("base_balance_units >= 0", name="ck_participation_account_balance"),
        sa.ForeignKeyConstraint(["policy_version_id"], ["participation_policy_versions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "action_category", name="uq_participation_account_user_action"),
    )
    for column in ("user_id", "action_category", "policy_version_id"):
        op.create_index(f"ix_participation_accounts_{column}", "participation_accounts", [column])

    op.create_table(
        "participation_ledger_entries",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("action_category", sa.String(length=40), nullable=False),
        sa.Column("entry_type", sa.String(length=40), nullable=False),
        sa.Column("amount_units", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=False),
        sa.Column("source_id", sa.String(), nullable=True),
        sa.Column("scope_type", sa.String(length=30), nullable=True),
        sa.Column("scope_id", sa.String(), nullable=True),
        sa.Column("policy_version_id", sa.String(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=100), nullable=True),
        sa.Column("domain_reference_type", sa.String(length=60), nullable=True),
        sa.Column("domain_reference_id", sa.String(), nullable=True),
        sa.Column("actor_user_id", sa.String(), nullable=True),
        sa.Column("reason_category", sa.String(length=80), nullable=True),
        sa.Column("reason_note", sa.String(length=500), nullable=True),
        sa.Column("reverses_entry_id", sa.String(), nullable=True),
        sa.Column("balance_after_units", sa.Integer(), nullable=False),
        sa.Column("correlation_id", sa.String(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("balance_after_units >= 0", name="ck_participation_ledger_balance"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["policy_version_id"], ["participation_policy_versions.id"]),
        sa.ForeignKeyConstraint(["reverses_entry_id"], ["participation_ledger_entries.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "action_category", "idempotency_key", name="uq_participation_ledger_idempotency"),
    )
    for column in ("user_id", "action_category", "entry_type", "policy_version_id", "correlation_id", "created_at"):
        op.create_index(f"ix_participation_ledger_entries_{column}", "participation_ledger_entries", [column])
    op.create_index(
        "ix_participation_ledger_user_action_created",
        "participation_ledger_entries",
        ["user_id", "action_category", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("participation_ledger_entries")
    op.drop_table("participation_accounts")
    op.drop_table("participation_profiles")
    op.drop_table("participation_allowance_policies")
    op.drop_table("participation_policy_versions")