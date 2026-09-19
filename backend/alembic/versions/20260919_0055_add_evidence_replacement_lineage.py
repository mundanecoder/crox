"""add evidence replacement lineage

Revision ID: 20260919_0055
Revises: 20260919_0054
Create Date: 2026-09-19 01:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260919_0055"
down_revision: str | Sequence[str] | None = "20260919_0054"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.add_column(
            sa.Column("replaces_evidence_id", sa.String(), nullable=True)
        )
        batch_op.create_index(
            "ix_issue_request_attachments_replaces_evidence_id",
            ["replaces_evidence_id"],
        )

    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_event_type",
            type_="check",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_event_type",
            "event_type IN ("
            "'evidence_uploaded', "
            "'evidence_type_updated', "
            "'evidence_deleted_before_review', "
            "'evidence_replacement_created', "
            "'evidence_approved', "
            "'evidence_rejected', "
            "'evidence_hidden', "
            "'evidence_removal_requested', "
            "'evidence_removal_denied', "
            "'evidence_restored', "
            "'evidence_removed', "
            "'evidence_emergency_hidden', "
            "'evidence_force_removed'"
            ")",
        )


def downgrade() -> None:
    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_event_type",
            type_="check",
        )

    op.execute(
        """
        DELETE FROM issue_request_attachment_events
        WHERE event_type = 'evidence_replacement_created'
        """
    )

    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_event_type",
            "event_type IN ("
            "'evidence_uploaded', "
            "'evidence_type_updated', "
            "'evidence_deleted_before_review', "
            "'evidence_approved', "
            "'evidence_rejected', "
            "'evidence_hidden', "
            "'evidence_removal_requested', "
            "'evidence_removal_denied', "
            "'evidence_restored', "
            "'evidence_removed', "
            "'evidence_emergency_hidden', "
            "'evidence_force_removed'"
            ")",
        )

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_index("ix_issue_request_attachments_replaces_evidence_id")
        batch_op.drop_column("replaces_evidence_id")
