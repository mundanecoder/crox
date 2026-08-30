"""add issue request pending updates

Revision ID: 20260829_0011
Revises: 20260829_0010
Create Date: 2026-08-29
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260829_0011"
down_revision: str | None = "20260829_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("issue_requests", sa.Column("pending_title", sa.String(length=160), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_description", sa.Text(), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_topic", sa.String(length=80), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_scope", sa.String(length=40), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_location", sa.String(length=160), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_latitude", sa.Float(), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_longitude", sa.Float(), nullable=True))
    op.add_column("issue_requests", sa.Column("pending_evidence_note", sa.Text(), nullable=True))
    op.add_column(
        "issue_requests",
        sa.Column("pending_duplicate_check_status", sa.String(length=40), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_duplicate_filter_bits", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_possible_duplicate_issue_request_id", sa.String(), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_update_created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_issue_requests_pending_possible_duplicate_issue_request_id",
        "issue_requests",
        ["pending_possible_duplicate_issue_request_id"],
    )
    op.create_index(
        "ix_issue_requests_pending_update_created_at",
        "issue_requests",
        ["pending_update_created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_issue_requests_pending_update_created_at",
        table_name="issue_requests",
    )
    op.drop_index(
        "ix_issue_requests_pending_possible_duplicate_issue_request_id",
        table_name="issue_requests",
    )
    op.drop_column("issue_requests", "pending_update_created_at")
    op.drop_column("issue_requests", "pending_possible_duplicate_issue_request_id")
    op.drop_column("issue_requests", "pending_duplicate_filter_bits")
    op.drop_column("issue_requests", "pending_duplicate_check_status")
    op.drop_column("issue_requests", "pending_evidence_note")
    op.drop_column("issue_requests", "pending_longitude")
    op.drop_column("issue_requests", "pending_latitude")
    op.drop_column("issue_requests", "pending_location")
    op.drop_column("issue_requests", "pending_scope")
    op.drop_column("issue_requests", "pending_topic")
    op.drop_column("issue_requests", "pending_description")
    op.drop_column("issue_requests", "pending_title")
