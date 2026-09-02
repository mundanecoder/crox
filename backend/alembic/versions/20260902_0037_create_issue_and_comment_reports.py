"""create issue and comment reports

Revision ID: 20260902_0037
Revises: 20260902_0036
Create Date: 2026-09-02 18:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op


revision: str = "20260902_0037"
down_revision: str | Sequence[str] | None = "20260902_0036"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_reports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("reporter_user_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "issue_id",
            "reporter_user_id",
            name="uq_issue_reports_issue_reporter",
        ),
    )
    op.create_index(op.f("ix_issue_reports_created_at"), "issue_reports", ["created_at"])
    op.create_index(op.f("ix_issue_reports_issue_id"), "issue_reports", ["issue_id"])
    op.create_index(op.f("ix_issue_reports_reason"), "issue_reports", ["reason"])
    op.create_index(
        op.f("ix_issue_reports_reporter_user_id"),
        "issue_reports",
        ["reporter_user_id"],
    )

    op.create_table(
        "issue_comment_reports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("comment_id", sa.String(), nullable=False),
        sa.Column("reporter_user_id", sa.String(), nullable=False),
        sa.Column("reason", sa.String(length=80), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["comment_id"], ["issue_comments.id"]),
        sa.ForeignKeyConstraint(["reporter_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "comment_id",
            "reporter_user_id",
            name="uq_issue_comment_reports_comment_reporter",
        ),
    )
    op.create_index(
        op.f("ix_issue_comment_reports_comment_id"),
        "issue_comment_reports",
        ["comment_id"],
    )
    op.create_index(
        op.f("ix_issue_comment_reports_created_at"),
        "issue_comment_reports",
        ["created_at"],
    )
    op.create_index(
        op.f("ix_issue_comment_reports_reason"),
        "issue_comment_reports",
        ["reason"],
    )
    op.create_index(
        op.f("ix_issue_comment_reports_reporter_user_id"),
        "issue_comment_reports",
        ["reporter_user_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_issue_comment_reports_reporter_user_id"),
        table_name="issue_comment_reports",
    )
    op.drop_index(
        op.f("ix_issue_comment_reports_reason"),
        table_name="issue_comment_reports",
    )
    op.drop_index(
        op.f("ix_issue_comment_reports_created_at"),
        table_name="issue_comment_reports",
    )
    op.drop_index(
        op.f("ix_issue_comment_reports_comment_id"),
        table_name="issue_comment_reports",
    )
    op.drop_table("issue_comment_reports")

    op.drop_index(
        op.f("ix_issue_reports_reporter_user_id"),
        table_name="issue_reports",
    )
    op.drop_index(op.f("ix_issue_reports_reason"), table_name="issue_reports")
    op.drop_index(op.f("ix_issue_reports_issue_id"), table_name="issue_reports")
    op.drop_index(op.f("ix_issue_reports_created_at"), table_name="issue_reports")
    op.drop_table("issue_reports")
