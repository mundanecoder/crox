"""add issue request auto approve permission

Revision ID: 20260910_0046
Revises: 20260910_0045
Create Date: 2026-09-10 04:10:00.000000
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa

from alembic import op


revision: str = "20260910_0046"
down_revision: str | Sequence[str] | None = "20260910_0045"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    role_permissions = sa.table(
        "role_permissions",
        sa.column("id", sa.String()),
        sa.column("platform_role", sa.String()),
        sa.column("feature", sa.String()),
        sa.column("action", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    now = datetime.now(UTC)
    op.bulk_insert(
        role_permissions,
        [
            {
                "id": str(uuid4()),
                "platform_role": "moderator",
                "feature": "issue_request",
                "action": "auto_approve",
                "created_at": now,
                "updated_at": now,
            },
        ],
    )


def downgrade() -> None:
    op.execute(
        "DELETE FROM role_permissions "
        "WHERE feature = 'issue_request' AND action = 'auto_approve'"
    )
