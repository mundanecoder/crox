"""backfill approved issue images

Revision ID: 20260830_0013
Revises: 20260830_0012
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0013"
down_revision: str | None = "20260830_0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE issue_request_attachments
            SET status = 'approved'
            WHERE status = 'submitted'
              AND issue_request_id IN (
                SELECT id FROM issue_requests WHERE status = 'approved'
              )
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE issues
            SET
              primary_image_storage_key = (
                SELECT attachment.storage_key
                FROM issue_request_attachments AS attachment
                WHERE attachment.issue_request_id = issues.source_issue_request_id
                  AND attachment.attachment_type = 'image'
                  AND attachment.status = 'approved'
                ORDER BY attachment.created_at DESC
                LIMIT 1
              ),
              primary_image_file_name = (
                SELECT attachment.file_name
                FROM issue_request_attachments AS attachment
                WHERE attachment.issue_request_id = issues.source_issue_request_id
                  AND attachment.attachment_type = 'image'
                  AND attachment.status = 'approved'
                ORDER BY attachment.created_at DESC
                LIMIT 1
              ),
              primary_image_content_type = (
                SELECT attachment.content_type
                FROM issue_request_attachments AS attachment
                WHERE attachment.issue_request_id = issues.source_issue_request_id
                  AND attachment.attachment_type = 'image'
                  AND attachment.status = 'approved'
                ORDER BY attachment.created_at DESC
                LIMIT 1
              )
            WHERE primary_image_storage_key IS NULL
              AND source_issue_request_id IS NOT NULL
              AND EXISTS (
                SELECT 1
                FROM issue_request_attachments AS attachment
                WHERE attachment.issue_request_id = issues.source_issue_request_id
                  AND attachment.attachment_type = 'image'
                  AND attachment.status = 'approved'
              )
            """
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE issues
            SET
              primary_image_storage_key = NULL,
              primary_image_file_name = NULL,
              primary_image_content_type = NULL
            """
        )
    )
