"""add user account restrictions

Revision ID: 20260902_0036
Revises: 20260901_0035
Create Date: 2026-09-02 16:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260902_0036"
down_revision: str | Sequence[str] | None = "20260901_0035"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "account_status",
                sa.String(length=40),
                nullable=False,
                server_default="active",
            )
        )
        batch_op.add_column(
            sa.Column("suspended_until", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("restriction_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("restriction_note", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("restricted_by_user_id", sa.String(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("restricted_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.create_index("ix_users_account_status", ["account_status"])
        batch_op.create_index(
            "ix_users_restricted_by_user_id", ["restricted_by_user_id"]
        )
        batch_op.create_foreign_key(
            "fk_users_restricted_by_user_id_users",
            "users",
            ["restricted_by_user_id"],
            ["id"],
        )
        batch_op.alter_column("account_status", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "fk_users_restricted_by_user_id_users", type_="foreignkey"
        )
        batch_op.drop_index("ix_users_restricted_by_user_id")
        batch_op.drop_index("ix_users_account_status")
        batch_op.drop_column("restricted_at")
        batch_op.drop_column("restricted_by_user_id")
        batch_op.drop_column("restriction_note")
        batch_op.drop_column("restriction_reason")
        batch_op.drop_column("suspended_until")
        batch_op.drop_column("account_status")
