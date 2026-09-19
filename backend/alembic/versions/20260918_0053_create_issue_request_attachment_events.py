"""create issue request attachment events

Revision ID: 20260918_0053
Revises: 20260918_0052
Create Date: 2026-09-18 20:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260918_0053"
down_revision: str | Sequence[str] | None = "20260918_0052"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_request_attachment_events",
        sa.Column("event_id", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("request_id", sa.String(), nullable=False),
        sa.Column("room_id", sa.String(), nullable=True),
        sa.Column("evidence_id", sa.String(), nullable=False),
        sa.Column("actor_id", sa.String(), nullable=False),
        sa.Column("actor_role", sa.String(length=80), nullable=True),
        sa.Column("from_status", sa.String(length=40), nullable=True),
        sa.Column("to_status", sa.String(length=40), nullable=False),
        sa.Column("from_visibility", sa.String(length=40), nullable=True),
        sa.Column("to_visibility", sa.String(length=40), nullable=False),
        sa.Column("reason_code", sa.String(length=80), nullable=True),
        sa.Column("internal_reason", sa.Text(), nullable=True),
        sa.Column("public_reason", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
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
            name="ck_issue_request_attachment_events_event_type",
        ),
        sa.CheckConstraint(
            "reason_code IS NULL OR reason_code IN ("
            "'privacy_risk', "
            "'personal_information', "
            "'wrong_document', "
            "'duplicate_evidence', "
            "'misleading_context', "
            "'copyright_complaint', "
            "'illegal_content', "
            "'abusive_content', "
            "'irrelevant_evidence', "
            "'fabricated_or_unverifiable', "
            "'safety_risk', "
            "'user_requested_removal'"
            ")",
            name="ck_issue_request_attachment_events_reason_code",
        ),
        sa.CheckConstraint(
            "from_status IS NULL OR from_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed'"
            ")",
            name="ck_issue_request_attachment_events_from_status",
        ),
        sa.CheckConstraint(
            "to_status IN ("
            "'pending_review', "
            "'approved', "
            "'rejected', "
            "'hidden', "
            "'removal_requested', "
            "'removed'"
            ")",
            name="ck_issue_request_attachment_events_to_status",
        ),
        sa.CheckConstraint(
            "from_visibility IS NULL OR from_visibility IN ('private', 'public', 'hidden')",
            name="ck_issue_request_attachment_events_from_visibility",
        ),
        sa.CheckConstraint(
            "to_visibility IN ('private', 'public', 'hidden')",
            name="ck_issue_request_attachment_events_to_visibility",
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index(
        "ix_issue_request_attachment_events_event_type",
        "issue_request_attachment_events",
        ["event_type"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_request_id",
        "issue_request_attachment_events",
        ["request_id"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_room_id",
        "issue_request_attachment_events",
        ["room_id"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_evidence_id",
        "issue_request_attachment_events",
        ["evidence_id"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_actor_id",
        "issue_request_attachment_events",
        ["actor_id"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_created_at",
        "issue_request_attachment_events",
        ["created_at"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_evidence_created",
        "issue_request_attachment_events",
        ["evidence_id", "created_at"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_request_created",
        "issue_request_attachment_events",
        ["request_id", "created_at"],
    )
    op.create_index(
        "ix_issue_request_attachment_events_type_created",
        "issue_request_attachment_events",
        ["event_type", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_issue_request_attachment_events_type_created",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_request_created",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_evidence_created",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_created_at",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_actor_id",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_evidence_id",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_room_id",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_request_id",
        table_name="issue_request_attachment_events",
    )
    op.drop_index(
        "ix_issue_request_attachment_events_event_type",
        table_name="issue_request_attachment_events",
    )
    op.drop_table("issue_request_attachment_events")
