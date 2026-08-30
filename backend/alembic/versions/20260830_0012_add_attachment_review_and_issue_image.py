"""add attachment review and issue image

Revision ID: 20260830_0012
Revises: 20260829_0011
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0012"
down_revision: str | None = "20260829_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.add_column(
            sa.Column(
                "status",
                sa.String(length=40),
                nullable=False,
                server_default="submitted",
            )
        )
        batch_op.add_column(sa.Column("reviewed_by_user_id", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("review_reason", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.create_index("ix_issue_request_attachments_status", ["status"])
        batch_op.create_index(
            "ix_issue_request_attachments_reviewed_by_user_id",
            ["reviewed_by_user_id"],
        )
        batch_op.create_foreign_key(
            "fk_issue_request_attachments_reviewed_by_user_id_users",
            "users",
            ["reviewed_by_user_id"],
            ["id"],
        )

    with op.batch_alter_table("issues") as batch_op:
        batch_op.add_column(
            sa.Column("primary_image_storage_key", sa.String(length=512), nullable=True)
        )
        batch_op.add_column(
            sa.Column("primary_image_file_name", sa.String(length=255), nullable=True)
        )
        batch_op.add_column(
            sa.Column("primary_image_content_type", sa.String(length=160), nullable=True)
        )
        batch_op.create_index(
            "ix_issues_primary_image_storage_key",
            ["primary_image_storage_key"],
        )


def downgrade() -> None:
    with op.batch_alter_table("issues") as batch_op:
        batch_op.drop_index("ix_issues_primary_image_storage_key")
        batch_op.drop_column("primary_image_content_type")
        batch_op.drop_column("primary_image_file_name")
        batch_op.drop_column("primary_image_storage_key")

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_constraint(
            "fk_issue_request_attachments_reviewed_by_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_issue_request_attachments_reviewed_by_user_id")
        batch_op.drop_index("ix_issue_request_attachments_status")
        batch_op.drop_column("reviewed_at")
        batch_op.drop_column("review_reason")
        batch_op.drop_column("reviewed_by_user_id")
        batch_op.drop_column("status")
