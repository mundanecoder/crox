"""expand non-restricted comment allowances

Revision ID: 20260901_0035
Revises: 20260901_0034
Create Date: 2026-09-01 15:00:00.000000
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0035"
down_revision: str | Sequence[str] | None = "20260901_0034"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_VERSION = "uat-2026-09-v1"
NEW_VERSION = "uat-2026-09-v2"
CAPACITIES = {
    "new": 24_000,
    "standard": 24_000,
    "trusted": 24_000,
    "restricted": 1_000,
}
OLD_CAPACITIES = {
    "new": 6_000,
    "standard": 12_000,
    "trusted": 24_000,
    "restricted": 1_000,
}


def upgrade() -> None:
    connection = op.get_bind()
    now = datetime.now(UTC)
    new_version_id = str(uuid4())

    policy_versions = sa.table(
        "participation_policy_versions",
        sa.column("id", sa.String()),
        sa.column("version", sa.String()),
        sa.column("status", sa.String()),
        sa.column("effective_at", sa.DateTime(timezone=True)),
        sa.column("change_reason", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    allowance_policies = sa.table(
        "participation_allowance_policies",
        sa.column("id", sa.String()),
        sa.column("policy_version_id", sa.String()),
        sa.column("trust_level", sa.String()),
        sa.column("action_category", sa.String()),
        sa.column("mode", sa.String()),
        sa.column("capacity_units", sa.Integer()),
        sa.column("refill_units", sa.Integer()),
        sa.column("refill_period_seconds", sa.Integer()),
        sa.column("action_cost_units", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )

    connection.execute(
        policy_versions.insert().values(
            id=new_version_id,
            version=NEW_VERSION,
            status="draft",
            effective_at=None,
            change_reason="Expand all non-restricted comment allowances to 24 credits.",
            created_at=now,
        )
    )
    connection.execute(
        allowance_policies.insert(),
        [
            {
                "id": str(uuid4()),
                "policy_version_id": new_version_id,
                "trust_level": trust_level,
                "action_category": "comment",
                "mode": "observe",
                "capacity_units": capacity,
                "refill_units": capacity,
                "refill_period_seconds": 86_400,
                "action_cost_units": 1_000,
                "created_at": now,
            }
            for trust_level, capacity in CAPACITIES.items()
        ],
    )

    old_version_id = connection.execute(
        sa.select(policy_versions.c.id).where(policy_versions.c.version == OLD_VERSION)
    ).scalar_one_or_none()
    if old_version_id is None:
        return

    profiles = sa.table(
        "participation_profiles",
        sa.column("user_id", sa.String()),
        sa.column("trust_level", sa.String()),
        sa.column("policy_version_id", sa.String()),
    )
    accounts = sa.table(
        "participation_accounts",
        sa.column("user_id", sa.String()),
        sa.column("action_category", sa.String()),
        sa.column("base_balance_units", sa.Integer()),
        sa.column("policy_version_id", sa.String()),
    )
    ledger = sa.table(
        "participation_ledger_entries",
        sa.column("id", sa.String()),
        sa.column("user_id", sa.String()),
        sa.column("action_category", sa.String()),
        sa.column("entry_type", sa.String()),
        sa.column("amount_units", sa.Integer()),
        sa.column("source_type", sa.String()),
        sa.column("policy_version_id", sa.String()),
        sa.column("balance_after_units", sa.Integer()),
        sa.column("correlation_id", sa.String()),
        sa.column("metadata_json", sa.JSON()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )

    rows = connection.execute(
        sa.select(
            profiles.c.user_id,
            profiles.c.trust_level,
            accounts.c.base_balance_units,
        ).select_from(
            profiles.join(
                accounts,
                sa.and_(
                    accounts.c.user_id == profiles.c.user_id,
                    accounts.c.action_category == "comment",
                ),
            )
        ).where(profiles.c.policy_version_id == old_version_id)
    ).all()

    for user_id, trust_level, balance in rows:
        adjustment = CAPACITIES[trust_level] - OLD_CAPACITIES[trust_level]
        new_balance = min(CAPACITIES[trust_level], balance + adjustment)
        connection.execute(
            accounts.update()
            .where(
                accounts.c.user_id == user_id,
                accounts.c.action_category == "comment",
            )
            .values(base_balance_units=new_balance, policy_version_id=new_version_id)
        )
        if adjustment:
            connection.execute(
                ledger.insert().values(
                    id=str(uuid4()),
                    user_id=user_id,
                    action_category="comment",
                    entry_type="policy_adjustment",
                    amount_units=adjustment,
                    source_type="administrative",
                    policy_version_id=new_version_id,
                    balance_after_units=new_balance,
                    correlation_id=str(uuid4()),
                    metadata_json={"from_policy": OLD_VERSION, "to_policy": NEW_VERSION},
                    created_at=now,
                )
            )

    connection.execute(
        profiles.update()
        .where(profiles.c.policy_version_id == old_version_id)
        .values(policy_version_id=new_version_id)
    )


def downgrade() -> None:
    connection = op.get_bind()
    old_version_id = connection.execute(
        sa.text(
            "SELECT id FROM participation_policy_versions WHERE version = :version"
        ),
        {"version": OLD_VERSION},
    ).scalar_one_or_none()
    new_version_id = connection.execute(
        sa.text(
            "SELECT id FROM participation_policy_versions WHERE version = :version"
        ),
        {"version": NEW_VERSION},
    ).scalar_one_or_none()
    if old_version_id is None or new_version_id is None:
        return

    profile_rows = connection.execute(
        sa.text("SELECT user_id, trust_level FROM participation_profiles")
    ).all()
    for user_id, trust_level in profile_rows:
        adjustment = CAPACITIES[trust_level] - OLD_CAPACITIES[trust_level]
        connection.execute(
            sa.text(
                "UPDATE participation_accounts "
                "SET base_balance_units = MAX(0, base_balance_units - :adjustment), "
                "policy_version_id = :old_version_id "
                "WHERE user_id = :user_id AND action_category = 'comment'"
            ),
            {
                "adjustment": adjustment,
                "old_version_id": old_version_id,
                "user_id": user_id,
            },
        )

    connection.execute(
        sa.text(
            "DELETE FROM participation_ledger_entries "
            "WHERE policy_version_id = :new_version_id AND entry_type = 'policy_adjustment'"
        ),
        {"new_version_id": new_version_id},
    )
    connection.execute(
        sa.text(
            "UPDATE participation_profiles SET policy_version_id = :old_version_id "
            "WHERE policy_version_id = :new_version_id"
        ),
        {"old_version_id": old_version_id, "new_version_id": new_version_id},
    )
    connection.execute(
        sa.text(
            "DELETE FROM participation_allowance_policies "
            "WHERE policy_version_id = :new_version_id"
        ),
        {"new_version_id": new_version_id},
    )
    connection.execute(
        sa.text("DELETE FROM participation_policy_versions WHERE id = :new_version_id"),
        {"new_version_id": new_version_id},
    )