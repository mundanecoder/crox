"""add video safety frames

Revision ID: 20260908_0042
Revises: 20260903_0041
Create Date: 2026-09-08 02:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260908_0042"
down_revision: str | Sequence[str] | None = "20260903_0041"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.add_column(
            sa.Column(
                "safety_frame_object_keys",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'[]'"),
            )
        )

    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.alter_column("safety_frame_object_keys", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.drop_column("safety_frame_object_keys")
