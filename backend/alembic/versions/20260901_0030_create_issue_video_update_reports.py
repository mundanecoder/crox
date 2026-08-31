"""create issue video update reports

Revision ID: 20260901_0030
Revises: 20260901_0029
Create Date: 2026-09-01 02:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260901_0030"
down_revision: str | None = "20260901_0029"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_video_update_reports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("video_update_id", sa.String(), nullable=False),
        sa.Column("reporter_user_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["video_update_id"], ["issue_video_updates.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "video_update_id",
            "reporter_user_id",
            name="uq_issue_video_update_reports_update_reporter",
        ),
    )
    op.create_index(
        op.f("ix_issue_video_update_reports_created_at"),
        "issue_video_update_reports",
        ["created_at"],
    )
    op.create_index(
        op.f("ix_issue_video_update_reports_reason"),
        "issue_video_update_reports",
        ["reason"],
    )
    op.create_index(
        op.f("ix_issue_video_update_reports_reporter_user_id"),
        "issue_video_update_reports",
        ["reporter_user_id"],
    )
    op.create_index(
        op.f("ix_issue_video_update_reports_video_update_id"),
        "issue_video_update_reports",
        ["video_update_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_issue_video_update_reports_video_update_id"),
        table_name="issue_video_update_reports",
    )
    op.drop_index(
        op.f("ix_issue_video_update_reports_reporter_user_id"),
        table_name="issue_video_update_reports",
    )
    op.drop_index(
        op.f("ix_issue_video_update_reports_reason"),
        table_name="issue_video_update_reports",
    )
    op.drop_index(
        op.f("ix_issue_video_update_reports_created_at"),
        table_name="issue_video_update_reports",
    )
    op.drop_table("issue_video_update_reports")
