"""add issue request retention status

Revision ID: 20260919_0056
Revises: 20260919_0055
Create Date: 2026-09-19 16:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260919_0056"
down_revision: str | Sequence[str] | None = "20260919_0055"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.add_column(
            sa.Column(
                "retention_status",
                sa.String(length=40),
                nullable=False,
                server_default="active",
            )
        )
        batch_op.add_column(
            sa.Column("tombstoned_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("tombstoned_by_user_id", sa.String(), nullable=True))
        batch_op.add_column(
            sa.Column("tombstone_actor_role", sa.String(length=80), nullable=True)
        )
        batch_op.add_column(
            sa.Column("tombstone_reason", sa.String(length=80), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_issue_requests_tombstoned_by_user_id_users",
            "users",
            ["tombstoned_by_user_id"],
            ["id"],
        )
        batch_op.create_check_constraint(
            "ck_issue_requests_retention_status",
            "retention_status IN ('active', 'tombstoned')",
        )
        batch_op.create_check_constraint(
            "ck_issue_requests_tombstone_reason",
            "tombstone_reason IS NULL OR tombstone_reason IN "
            "('requester_deleted', 'admin_removed')",
        )
        batch_op.create_index(
            "ix_issue_requests_retention_status",
            ["retention_status"],
        )

    op.execute(
        """
        UPDATE issue_requests
        SET retention_status = 'active'
        WHERE retention_status IS NULL
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.drop_index("ix_issue_requests_retention_status")
        batch_op.drop_constraint(
            "ck_issue_requests_tombstone_reason",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_requests_retention_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "fk_issue_requests_tombstoned_by_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("tombstone_reason")
        batch_op.drop_column("tombstone_actor_role")
        batch_op.drop_column("tombstoned_by_user_id")
        batch_op.drop_column("tombstoned_at")
        batch_op.drop_column("retention_status")
