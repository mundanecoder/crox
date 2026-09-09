"""add moderator invites and state scope

Revision ID: 20260910_0044
Revises: 20260909_0043
Create Date: 2026-09-10 00:30:00.000000
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op


revision: str = "20260910_0044"
down_revision: str | Sequence[str] | None = "20260909_0043"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

role_permissions_table = sa.table(
    "role_permissions",
    sa.column("id", sa.String()),
    sa.column("platform_role", sa.String()),
    sa.column("feature", sa.String()),
    sa.column("action", sa.String()),
    sa.column("created_at", sa.DateTime(timezone=True)),
    sa.column("updated_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.add_column(sa.Column("state", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("district", sa.String(length=80), nullable=True))
        batch_op.add_column(
            sa.Column("pending_state", sa.String(length=80), nullable=True)
        )
        batch_op.add_column(
            sa.Column("pending_district", sa.String(length=80), nullable=True)
        )
        batch_op.create_index("ix_issue_requests_state", ["state"], unique=False)
        batch_op.create_index("ix_issue_requests_district", ["district"], unique=False)

    with op.batch_alter_table("issues") as batch_op:
        batch_op.add_column(sa.Column("state", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("district", sa.String(length=80), nullable=True))
        batch_op.create_index("ix_issues_state", ["state"], unique=False)
        batch_op.create_index("ix_issues_district", ["district"], unique=False)

    op.create_table(
        "moderator_invitations",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("token", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("invited_user_id", sa.String(), nullable=True),
        sa.Column("invited_by_admin_id", sa.String(), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=False),
        sa.Column("district", sa.String(length=80), nullable=True),
        sa.Column("topics", sa.JSON(), nullable=False),
        sa.Column("allowed_actions", sa.JSON(), nullable=False),
        sa.Column("invitation_reason", sa.Text(), nullable=False),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_by_user_id", sa.String(), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acceptance_full_name", sa.String(length=160), nullable=True),
        sa.Column("acceptance_location", sa.String(length=160), nullable=True),
        sa.Column("acceptance_reason", sa.Text(), nullable=True),
        sa.Column("acceptance_experience", sa.Text(), nullable=True),
        sa.Column("acceptance_affiliation", sa.Text(), nullable=True),
        sa.Column("conflict_of_interest", sa.Text(), nullable=True),
        sa.Column("reviewed_by_admin_id", sa.String(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["accepted_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["invited_by_admin_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["invited_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_admin_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_moderator_invitations_token",
        "moderator_invitations",
        ["token"],
        unique=True,
    )
    op.create_index(
        "ix_moderator_invitations_email",
        "moderator_invitations",
        ["email"],
        unique=False,
    )
    op.create_index(
        "ix_moderator_invitations_status",
        "moderator_invitations",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_moderator_invitations_state",
        "moderator_invitations",
        ["state"],
        unique=False,
    )

    op.create_table(
        "moderator_assignments",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("assigned_by_admin_id", sa.String(), nullable=False),
        sa.Column("source_invitation_id", sa.String(), nullable=True),
        sa.Column("state", sa.String(length=80), nullable=False),
        sa.Column("district", sa.String(length=80), nullable=True),
        sa.Column("topics", sa.JSON(), nullable=False),
        sa.Column("allowed_actions", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_by_admin_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["source_invitation_id"], ["moderator_invitations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_moderator_assignments_user_id",
        "moderator_assignments",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_moderator_assignments_state",
        "moderator_assignments",
        ["state"],
        unique=False,
    )
    op.create_index(
        "ix_moderator_assignments_status",
        "moderator_assignments",
        ["status"],
        unique=False,
    )

    op.execute(
        "DELETE FROM role_permissions "
        "WHERE platform_role = 'normal_user' "
        "AND feature = 'issue_request' "
        "AND action = 'create'"
    )


def downgrade() -> None:
    op.bulk_insert(
        role_permissions_table,
        [
            {
                "id": str(uuid4()),
                "platform_role": "normal_user",
                "feature": "issue_request",
                "action": "create",
                "created_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
            }
        ],
    )
    op.drop_index("ix_moderator_assignments_status", table_name="moderator_assignments")
    op.drop_index("ix_moderator_assignments_state", table_name="moderator_assignments")
    op.drop_index("ix_moderator_assignments_user_id", table_name="moderator_assignments")
    op.drop_table("moderator_assignments")
    op.drop_index("ix_moderator_invitations_state", table_name="moderator_invitations")
    op.drop_index("ix_moderator_invitations_status", table_name="moderator_invitations")
    op.drop_index("ix_moderator_invitations_email", table_name="moderator_invitations")
    op.drop_index("ix_moderator_invitations_token", table_name="moderator_invitations")
    op.drop_table("moderator_invitations")

    with op.batch_alter_table("issues") as batch_op:
        batch_op.drop_index("ix_issues_district")
        batch_op.drop_index("ix_issues_state")
        batch_op.drop_column("district")
        batch_op.drop_column("state")

    with op.batch_alter_table("issue_requests") as batch_op:
        batch_op.drop_index("ix_issue_requests_district")
        batch_op.drop_index("ix_issue_requests_state")
        batch_op.drop_column("pending_district")
        batch_op.drop_column("pending_state")
        batch_op.drop_column("district")
        batch_op.drop_column("state")
