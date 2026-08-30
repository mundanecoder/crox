"""create issue supports

Revision ID: 20260830_0015
Revises: 20260830_0014
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0015"
down_revision: str | None = "20260830_0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.add_column(
            sa.Column("support_count", sa.Integer(), nullable=False, server_default="0")
        )

    op.create_table(
        "issue_evidence_supports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("attachment_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["attachment_id"], ["issue_request_attachments.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "attachment_id",
            "user_id",
            name="uq_issue_evidence_supports_attachment_user",
        ),
    )
    op.create_index(
        "ix_issue_evidence_supports_attachment_id",
        "issue_evidence_supports",
        ["attachment_id"],
    )
    op.create_index(
        "ix_issue_evidence_supports_created_at",
        "issue_evidence_supports",
        ["created_at"],
    )
    op.create_index(
        "ix_issue_evidence_supports_user_id",
        "issue_evidence_supports",
        ["user_id"],
    )

    op.create_table(
        "issue_comment_supports",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("comment_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["comment_id"], ["issue_comments.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "comment_id",
            "user_id",
            name="uq_issue_comment_supports_comment_user",
        ),
    )
    op.create_index(
        "ix_issue_comment_supports_comment_id",
        "issue_comment_supports",
        ["comment_id"],
    )
    op.create_index(
        "ix_issue_comment_supports_created_at",
        "issue_comment_supports",
        ["created_at"],
    )
    op.create_index(
        "ix_issue_comment_supports_user_id",
        "issue_comment_supports",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_issue_comment_supports_user_id", table_name="issue_comment_supports")
    op.drop_index("ix_issue_comment_supports_created_at", table_name="issue_comment_supports")
    op.drop_index("ix_issue_comment_supports_comment_id", table_name="issue_comment_supports")
    op.drop_table("issue_comment_supports")

    op.drop_index("ix_issue_evidence_supports_user_id", table_name="issue_evidence_supports")
    op.drop_index("ix_issue_evidence_supports_created_at", table_name="issue_evidence_supports")
    op.drop_index("ix_issue_evidence_supports_attachment_id", table_name="issue_evidence_supports")
    op.drop_table("issue_evidence_supports")

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_column("support_count")
