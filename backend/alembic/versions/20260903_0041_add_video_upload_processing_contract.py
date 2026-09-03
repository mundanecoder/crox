"""add video upload processing contract

Revision ID: 20260903_0041
Revises: 20260903_0040
Create Date: 2026-09-03 15:55:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260903_0041"
down_revision: str | Sequence[str] | None = "20260903_0040"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.add_column(sa.Column("raw_object_key", sa.String(length=512), nullable=True))
        batch_op.add_column(
            sa.Column("processed_object_key", sa.String(length=512), nullable=True)
        )
        batch_op.add_column(
            sa.Column("thumbnail_object_key", sa.String(length=512), nullable=True)
        )
        batch_op.add_column(sa.Column("cdn_url", sa.String(length=1000), nullable=True))
        batch_op.add_column(sa.Column("source_size_bytes", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("processed_size_bytes", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("duration_seconds", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("moderation_status", sa.String(length=40), nullable=True)
        )
        batch_op.add_column(sa.Column("moderation_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("processing_error", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("published_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index(
            "ix_issue_video_updates_raw_object_key",
            ["raw_object_key"],
        )
        batch_op.create_index(
            "ix_issue_video_updates_processed_object_key",
            ["processed_object_key"],
        )
        batch_op.create_index(
            "ix_issue_video_updates_moderation_status",
            ["moderation_status"],
        )
        batch_op.create_index(
            "ix_issue_video_updates_published_at",
            ["published_at"],
        )

    op.execute(
        "UPDATE issue_video_updates "
        "SET raw_object_key = video_storage_key, "
        "source_size_bytes = video_size_bytes, "
        "processed_size_bytes = video_size_bytes "
        "WHERE raw_object_key IS NULL"
    )


def downgrade() -> None:
    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.drop_index("ix_issue_video_updates_published_at")
        batch_op.drop_index("ix_issue_video_updates_moderation_status")
        batch_op.drop_index("ix_issue_video_updates_processed_object_key")
        batch_op.drop_index("ix_issue_video_updates_raw_object_key")
        batch_op.drop_column("published_at")
        batch_op.drop_column("processing_error")
        batch_op.drop_column("moderation_reason")
        batch_op.drop_column("moderation_status")
        batch_op.drop_column("duration_seconds")
        batch_op.drop_column("processed_size_bytes")
        batch_op.drop_column("source_size_bytes")
        batch_op.drop_column("cdn_url")
        batch_op.drop_column("thumbnail_object_key")
        batch_op.drop_column("processed_object_key")
        batch_op.drop_column("raw_object_key")
