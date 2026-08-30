"""create issue request attachments

Revision ID: 20260829_0009
Revises: 20260827_0008
Create Date: 2026-08-29
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260829_0009"
down_revision: str | None = "20260827_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_request_attachments",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_request_id", sa.String(), nullable=False),
        sa.Column("uploader_user_id", sa.String(), nullable=False),
        sa.Column("attachment_type", sa.String(length=40), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=160), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["issue_request_id"], ["issue_requests.id"]),
        sa.ForeignKeyConstraint(["uploader_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key", name="uq_issue_request_attachments_storage_key"),
    )
    op.create_index(
        "ix_issue_request_attachments_issue_request_id",
        "issue_request_attachments",
        ["issue_request_id"],
    )
    op.create_index(
        "ix_issue_request_attachments_uploader_user_id",
        "issue_request_attachments",
        ["uploader_user_id"],
    )
    op.create_index(
        "ix_issue_request_attachments_attachment_type",
        "issue_request_attachments",
        ["attachment_type"],
    )
    op.create_index(
        "ix_issue_request_attachments_created_at",
        "issue_request_attachments",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_issue_request_attachments_created_at", table_name="issue_request_attachments")
    op.drop_index("ix_issue_request_attachments_attachment_type", table_name="issue_request_attachments")
    op.drop_index("ix_issue_request_attachments_uploader_user_id", table_name="issue_request_attachments")
    op.drop_index("ix_issue_request_attachments_issue_request_id", table_name="issue_request_attachments")
    op.drop_table("issue_request_attachments")
