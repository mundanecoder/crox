"""create issue video updates

Revision ID: 20260901_0029
Revises: 20260901_0028
Create Date: 2026-09-01 01:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260901_0029"
down_revision: str | Sequence[str] | None = "20260901_0028"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_video_updates",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("creator_user_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("caption", sa.Text(), nullable=False),
        sa.Column("video_storage_key", sa.String(length=512), nullable=False),
        sa.Column("video_file_name", sa.String(length=255), nullable=False),
        sa.Column("video_content_type", sa.String(length=160), nullable=False),
        sa.Column("video_size_bytes", sa.Integer(), nullable=False),
        sa.Column("video_width", sa.Integer(), nullable=False),
        sa.Column("video_height", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reviewed_by_user_id", sa.String(), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["creator_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_issue_video_updates_issue_id"),
        "issue_video_updates",
        ["issue_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_video_updates_creator_user_id"),
        "issue_video_updates",
        ["creator_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_video_updates_video_storage_key"),
        "issue_video_updates",
        ["video_storage_key"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_video_updates_status"),
        "issue_video_updates",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_video_updates_reviewed_by_user_id"),
        "issue_video_updates",
        ["reviewed_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_video_updates_created_at"),
        "issue_video_updates",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_issue_video_updates_created_at"), table_name="issue_video_updates")
    op.drop_index(
        op.f("ix_issue_video_updates_reviewed_by_user_id"),
        table_name="issue_video_updates",
    )
    op.drop_index(op.f("ix_issue_video_updates_status"), table_name="issue_video_updates")
    op.drop_index(
        op.f("ix_issue_video_updates_video_storage_key"),
        table_name="issue_video_updates",
    )
    op.drop_index(
        op.f("ix_issue_video_updates_creator_user_id"),
        table_name="issue_video_updates",
    )
    op.drop_index(op.f("ix_issue_video_updates_issue_id"), table_name="issue_video_updates")
    op.drop_table("issue_video_updates")
