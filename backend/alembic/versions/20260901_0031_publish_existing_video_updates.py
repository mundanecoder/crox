"""publish existing submitted video updates

Revision ID: 20260901_0031
Revises: 20260901_0030
Create Date: 2026-09-01 02:55:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260901_0031"
down_revision: str | None = "20260901_0030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "UPDATE issue_video_updates "
            "SET status = 'approved' "
            "WHERE status = 'submitted'"
        )
    )


def downgrade() -> None:
    pass
