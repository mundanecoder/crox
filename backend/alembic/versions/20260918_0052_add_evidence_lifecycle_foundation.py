"""add evidence lifecycle foundation

Revision ID: 20260918_0052
Revises: 20260917_0051
Create Date: 2026-09-18 19:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260918_0052"
down_revision: str | Sequence[str] | None = "20260917_0051"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.add_column(
            sa.Column(
                "evidence_type",
                sa.String(length=40),
                nullable=False,
                server_default="other",
            )
        )
        batch_op.add_column(
            sa.Column(
                "visibility",
                sa.String(length=40),
                nullable=False,
                server_default="private",
            )
        )
        batch_op.add_column(
            sa.Column(
                "storage_cleanup_status",
                sa.String(length=40),
                nullable=False,
                server_default="pending",
            )
        )
        batch_op.add_column(
            sa.Column("removal_reason_code", sa.String(length=80), nullable=True)
        )
        batch_op.add_column(
            sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("removed_by_user_id", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("internal_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("public_reason", sa.Text(), nullable=True))
        batch_op.create_foreign_key(
            "fk_issue_request_attachments_removed_by_user_id_users",
            "users",
            ["removed_by_user_id"],
            ["id"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_evidence_type",
            ["evidence_type"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_visibility",
            ["visibility"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_storage_cleanup_status",
            ["storage_cleanup_status"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_removal_reason_code",
            ["removal_reason_code"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_removed_at",
            ["removed_at"],
        )
        batch_op.create_index(
            "ix_issue_request_attachments_removed_by_user_id",
            ["removed_by_user_id"],
        )

    op.execute(
        """
        UPDATE issue_request_attachments
        SET status = 'pending_review'
        WHERE status = 'submitted'
        """
    )
    op.execute(
        """
        UPDATE issue_request_attachments
        SET visibility = CASE
            WHEN status = 'approved' THEN 'public'
            WHEN status IN ('hidden', 'removed') THEN 'hidden'
            WHEN status = 'removal_requested' THEN 'public'
            ELSE 'private'
        END
        """
    )
    op.execute(
        """
        UPDATE issue_request_attachments
        SET storage_cleanup_status = 'pending'
        WHERE storage_cleanup_status IS NULL
        """
    )
    op.execute(
        """
        UPDATE issue_request_attachments
        SET evidence_type = 'other'
        WHERE evidence_type IS NULL
        """
    )

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.create_check_constraint(
            "ck_issue_request_attachments_evidence_type",
            "evidence_type IN ("
            "'official_document', "
            "'government_link', "
            "'news_article', "
            "'photo', "
            "'video', "
            "'user_statement', "
            "'complaint_reference', "
            "'court_order', "
            "'notice', "
            "'receipt', "
            "'other'"
            ")",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachments_storage_cleanup_status",
            "storage_cleanup_status IN ('pending', 'scheduled', 'completed', 'failed')",
        )
        batch_op.create_check_constraint(
            "ck_issue_request_attachments_removal_reason_code",
            "removal_reason_code IS NULL OR removal_reason_code IN ("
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


def downgrade() -> None:
    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_constraint(
            "ck_issue_request_attachments_status_visibility",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachments_removal_reason_code",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachments_storage_cleanup_status",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_issue_request_attachments_evidence_type",
            type_="check",
        )

    op.execute(
        """
        UPDATE issue_request_attachments
        SET status = 'submitted'
        WHERE status = 'pending_review'
        """
    )
    op.execute(
        """
        UPDATE issue_request_attachments
        SET status = 'rejected'
        WHERE status IN ('hidden', 'removal_requested', 'removed')
        """
    )

    with op.batch_alter_table("issue_request_attachments") as batch_op:
        batch_op.drop_index("ix_issue_request_attachments_removed_by_user_id")
        batch_op.drop_index("ix_issue_request_attachments_removed_at")
        batch_op.drop_index("ix_issue_request_attachments_removal_reason_code")
        batch_op.drop_index("ix_issue_request_attachments_storage_cleanup_status")
        batch_op.drop_index("ix_issue_request_attachments_visibility")
        batch_op.drop_index("ix_issue_request_attachments_evidence_type")
        batch_op.drop_constraint(
            "fk_issue_request_attachments_removed_by_user_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("public_reason")
        batch_op.drop_column("internal_reason")
        batch_op.drop_column("removed_by_user_id")
        batch_op.drop_column("removed_at")
        batch_op.drop_column("removal_reason_code")
        batch_op.drop_column("storage_cleanup_status")
        batch_op.drop_column("visibility")
        batch_op.drop_column("evidence_type")
