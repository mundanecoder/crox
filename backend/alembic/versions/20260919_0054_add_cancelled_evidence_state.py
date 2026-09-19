"""add cancelled evidence state

Revision ID: 20260919_0054
Revises: 20260918_0053
Create Date: 2026-09-19 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op


revision: str = "20260919_0054"
down_revision: str | Sequence[str] | None = "20260918_0053"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachments_status_visibility",
            type_="check",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachments_status_visibility",
            "("
            "status = 'pending_review' AND visibility = 'private'"
            ") OR ("
            "status = 'approved' AND visibility = 'public'"
            ") OR ("
            "status = 'rejected' AND visibility = 'private'"
            ") OR ("
            "status = 'hidden' AND visibility = 'hidden'"
            ") OR ("
            "status = 'removal_requested' AND visibility IN ('public', 'hidden')"
            ") OR ("
            "status = 'removed' AND visibility = 'hidden'"
            ") OR ("
            "status = 'cancelled' AND visibility = 'hidden'"
            ")",
        )

    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_event_type",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_from_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_to_status",
            type_="check",
        )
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
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_from_status",
            "from_status IS NULL OR from_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed', "
            "'cancelled'"
            ")",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_to_status",
            "to_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed', "
            "'cancelled'"
            ")",
        )


def downgrade() -> None:
    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_to_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_from_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachment_events_event_type",
            type_="check",
        )

    op.execute(
        """
        DELETE FROM issue_request_attachment_events
        WHERE event_type IN (
            'evidence_type_updated',
            'evidence_deleted_before_review'
        )
        OR from_status = 'cancelled'
        OR to_status = 'cancelled'
        """
    )
    op.execute(
        """
        UPDATE issue_request_attachments
        SET status = 'pending_review', visibility = 'private'
        WHERE status = 'cancelled'
        """
    )

    with op.batch_alter_table("issue_request_attachment_events") as batch_op:
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_event_type",
            "event_type IN ("
            "'evidence_uploaded', "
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
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_from_status",
            "from_status IS NULL OR from_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed'"
            ")",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachment_events_to_status",
            "to_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed'"
            ")",
        )

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachments_status_visibility",
            type_="check",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachments_status_visibility",
            "("
            "status = 'pending_review' AND visibility = 'private'"
            ") OR ("
            "status = 'approved' AND visibility = 'public'"
            ") OR ("
            "status = 'rejected' AND visibility = 'private'"
            ") OR ("
            "status = 'hidden' AND visibility = 'hidden'"
            ") OR ("
            "status = 'removal_requested' AND visibility IN ('public', 'hidden')"
            ") OR ("
            "status = 'removed' AND visibility = 'hidden'"
            ")",
        )
