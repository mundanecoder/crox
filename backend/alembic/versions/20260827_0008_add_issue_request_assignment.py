"""add issue request assignment

Revision ID: 20260827_0008
Revises: 20260827_0007
Create Date: 2026-08-27
"""

from collections.abc import Sequence
from datetime import UTC, datetime

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0008"
down_revision: str | None = "20260827_0007"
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

ASSIGNMENT_PERMISSIONS = [
    ("moderator", "issue_request", "assign_reviewer"),
    ("admin", "issue_request", "assign_reviewer"),
]


def upgrade() -> None:
    now = datetime.now(UTC)
    op.add_column(
        "issue_requests",
        sa.Column("assigned_reviewer_user_id", sa.String(), nullable=True),
    )
    op.create_index(
        "ix_issue_requests_assigned_reviewer_user_id",
        "issue_requests",
        ["assigned_reviewer_user_id"],
    )
    op.bulk_insert(
        role_permissions_table,
        [
            {
                "id": f"{role}-{feature}-{action}",
                "platform_role": role,
                "feature": feature,
                "action": action,
                "created_at": now,
                "updated_at": now,
            }
            for role, feature, action in ASSIGNMENT_PERMISSIONS
        ],
    )


def downgrade() -> None:
    op.execute(
        "DELETE FROM role_permissions "
        "WHERE feature = 'issue_request' AND action = 'assign_reviewer'"
    )
    op.drop_index(
        "ix_issue_requests_assigned_reviewer_user_id",
        table_name="issue_requests",
    )
    op.drop_column("issue_requests", "assigned_reviewer_user_id")
