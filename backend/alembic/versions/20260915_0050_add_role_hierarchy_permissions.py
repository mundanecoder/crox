"""add role hierarchy permissions

Revision ID: 20260915_0050
Revises: 20260913_0049
Create Date: 2026-09-15 18:00:00.000000
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op


revision: str = "20260915_0050"
down_revision: str | Sequence[str] | None = "20260913_0049"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


role_permissions = sa.table(
    "role_permissions",
    sa.column("id", sa.String()),
    sa.column("platform_role", sa.String()),
    sa.column("feature", sa.String()),
    sa.column("action", sa.String()),
    sa.column("created_at", sa.DateTime(timezone=True)),
    sa.column("updated_at", sa.DateTime(timezone=True)),
)


def _add_permission(platform_role: str, feature: str, action: str) -> None:
    bind = op.get_bind()
    exists = bind.scalar(
        sa.select(sa.literal(1))
        .select_from(role_permissions)
        .where(
            role_permissions.c.platform_role == platform_role,
            role_permissions.c.feature == feature,
            role_permissions.c.action == action,
        )
        .limit(1)
    )
    if exists:
        return

    now = datetime.now(UTC)
    op.bulk_insert(
        role_permissions,
        [
            {
                "id": str(uuid4()),
                "platform_role": platform_role,
                "feature": feature,
                "action": action,
                "created_at": now,
                "updated_at": now,
            }
        ],
    )


def _delete_permission(platform_role: str, feature: str, action: str) -> None:
    op.execute(
        role_permissions.delete().where(
            role_permissions.c.platform_role == platform_role,
            role_permissions.c.feature == feature,
            role_permissions.c.action == action,
        )
    )


def upgrade() -> None:
    moderator_permissions = [
        ("issue", "view"),
        ("issue_request", "create"),
        ("issue_request", "view_own"),
        ("issue_request", "auto_approve"),
    ]
    super_moderator_permissions = [
        *moderator_permissions,
        ("issue_request", "view_queue"),
        ("issue_request", "review_issue_request"),
        ("issue_request", "assign_reviewer"),
        ("moderation", "view_queue"),
        ("moderation", "review_issue_request"),
    ]
    admin_permissions = [
        *super_moderator_permissions,
        ("admin", "manage_roles"),
        ("admin", "view_audit"),
    ]

    for feature, action in moderator_permissions:
        _add_permission("moderator", feature, action)
    for feature, action in super_moderator_permissions:
        _add_permission("super_moderator", feature, action)
    for role in ("admin", "super_admin"):
        for feature, action in admin_permissions:
            _add_permission(role, feature, action)

    for feature, action in [
        ("issue_request", "view_queue"),
        ("issue_request", "review_issue_request"),
        ("issue_request", "assign_reviewer"),
        ("moderation", "view_queue"),
        ("moderation", "review_issue_request"),
    ]:
        _delete_permission("moderator", feature, action)


def downgrade() -> None:
    for role in ("super_moderator", "super_admin"):
        op.execute(role_permissions.delete().where(role_permissions.c.platform_role == role))

    _delete_permission("admin", "issue_request", "auto_approve")

    for feature, action in [
        ("issue_request", "view_queue"),
        ("issue_request", "review_issue_request"),
        ("issue_request", "assign_reviewer"),
        ("moderation", "view_queue"),
        ("moderation", "review_issue_request"),
    ]:
        _add_permission("moderator", feature, action)
