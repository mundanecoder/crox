"""create role permissions

Revision ID: 20260827_0007
Revises: 20260827_0006
Create Date: 2026-08-27
"""

from collections.abc import Sequence
from datetime import UTC, datetime

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0007"
down_revision: str | None = "20260827_0006"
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

DEFAULT_ROLE_PERMISSIONS = [
    ("normal_user", "issue", "view"),
    ("normal_user", "issue_request", "create"),
    ("normal_user", "issue_request", "view_own"),
    ("moderator", "issue", "view"),
    ("moderator", "issue_request", "create"),
    ("moderator", "issue_request", "view_own"),
    ("moderator", "issue_request", "view_queue"),
    ("moderator", "issue_request", "review_issue_request"),
    ("moderator", "moderation", "view_queue"),
    ("moderator", "moderation", "review_issue_request"),
    ("admin", "issue", "view"),
    ("admin", "issue_request", "create"),
    ("admin", "issue_request", "view_own"),
    ("admin", "issue_request", "view_queue"),
    ("admin", "issue_request", "review_issue_request"),
    ("admin", "moderation", "view_queue"),
    ("admin", "moderation", "review_issue_request"),
    ("admin", "admin", "manage_roles"),
    ("admin", "admin", "view_audit"),
]


def upgrade() -> None:
    now = datetime.now(UTC)
    op.create_table(
        "role_permissions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("platform_role", sa.String(), nullable=False),
        sa.Column("feature", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "platform_role",
            "feature",
            "action",
            name="uq_role_permissions_role_feature_action",
        ),
    )
    op.create_index("ix_role_permissions_platform_role", "role_permissions", ["platform_role"])
    op.create_index("ix_role_permissions_feature", "role_permissions", ["feature"])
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
            for role, feature, action in DEFAULT_ROLE_PERMISSIONS
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_role_permissions_feature", table_name="role_permissions")
    op.drop_index("ix_role_permissions_platform_role", table_name="role_permissions")
    op.drop_table("role_permissions")
