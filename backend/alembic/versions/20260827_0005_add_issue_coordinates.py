"""add issue coordinates

Revision ID: 20260827_0005
Revises: 20260827_0004
Create Date: 2026-08-27
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260827_0005"
down_revision: str | None = "20260827_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("issue_requests", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("issue_requests", sa.Column("longitude", sa.Float(), nullable=True))
    op.add_column("issues", sa.Column("latitude", sa.Float(), nullable=True))
    op.add_column("issues", sa.Column("longitude", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("issues", "longitude")
    op.drop_column("issues", "latitude")
    op.drop_column("issue_requests", "longitude")
    op.drop_column("issue_requests", "latitude")
