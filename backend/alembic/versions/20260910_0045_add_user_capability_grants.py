"""add user capability grants

Revision ID: 20260910_0045
Revises: 20260910_0044
Create Date: 2026-09-10 03:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260910_0045"
down_revision: str | Sequence[str] | None = "20260910_0044"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_capability_grants",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("capability", sa.String(length=80), nullable=False),
        sa.Column("scope_type", sa.String(length=40), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=True),
        sa.Column("district", sa.String(length=80), nullable=True),
        sa.Column("issue_id", sa.String(), nullable=True),
        sa.Column("granted_by_admin_id", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_admin_id", sa.String(), nullable=True),
        sa.Column("revoke_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["granted_by_admin_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["revoked_by_admin_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_user_capability_grants_user_id",
        "user_capability_grants",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_capability",
        "user_capability_grants",
        ["capability"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_scope_type",
        "user_capability_grants",
        ["scope_type"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_state",
        "user_capability_grants",
        ["state"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_district",
        "user_capability_grants",
        ["district"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_issue_id",
        "user_capability_grants",
        ["issue_id"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_granted_by_admin_id",
        "user_capability_grants",
        ["granted_by_admin_id"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_expires_at",
        "user_capability_grants",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_revoked_at",
        "user_capability_grants",
        ["revoked_at"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_revoked_by_admin_id",
        "user_capability_grants",
        ["revoked_by_admin_id"],
        unique=False,
    )
    op.create_index(
        "ix_user_capability_grants_created_at",
        "user_capability_grants",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_user_capability_grants_created_at", table_name="user_capability_grants")
    op.drop_index(
        "ix_user_capability_grants_revoked_by_admin_id",
        table_name="user_capability_grants",
    )
    op.drop_index("ix_user_capability_grants_revoked_at", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_expires_at", table_name="user_capability_grants")
    op.drop_index(
        "ix_user_capability_grants_granted_by_admin_id",
        table_name="user_capability_grants",
    )
    op.drop_index("ix_user_capability_grants_issue_id", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_district", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_state", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_scope_type", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_capability", table_name="user_capability_grants")
    op.drop_index("ix_user_capability_grants_user_id", table_name="user_capability_grants")
    op.drop_table("user_capability_grants")
