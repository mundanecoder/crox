"""add clip report escalation and upload pause

Revision ID: 20260903_0039
Revises: 20260902_0038
Create Date: 2026-09-03 00:40:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260903_0039"
down_revision: str | Sequence[str] | None = "20260902_0038"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("video_upload_paused_until", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("video_upload_blocked_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("video_upload_restriction_reason", sa.Text(), nullable=True)
        )
        batch_op.create_index(
            "ix_users_video_upload_paused_until",
            ["video_upload_paused_until"],
        )
        batch_op.create_index(
            "ix_users_video_upload_blocked_at",
            ["video_upload_blocked_at"],
        )

    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.add_column(
            sa.Column("report_escalated_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("report_escalation_reason", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "report_escalation_count",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )
        batch_op.create_index(
            "ix_issue_video_updates_report_escalated_at",
            ["report_escalated_at"],
        )
        batch_op.alter_column("report_escalation_count", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("issue_video_updates") as batch_op:
        batch_op.drop_index("ix_issue_video_updates_report_escalated_at")
        batch_op.drop_column("report_escalation_count")
        batch_op.drop_column("report_escalation_reason")
        batch_op.drop_column("report_escalated_at")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_video_upload_blocked_at")
        batch_op.drop_index("ix_users_video_upload_paused_until")
        batch_op.drop_column("video_upload_restriction_reason")
        batch_op.drop_column("video_upload_blocked_at")
        batch_op.drop_column("video_upload_paused_until")
