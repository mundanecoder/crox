"""create issue help workflow

Revision ID: 20260830_0019
Revises: 20260830_0018
Create Date: 2026-08-30
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260830_0019"
down_revision: str | None = "20260830_0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "issue_help_applications",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("applicant_user_id", sa.String(), nullable=False),
        sa.Column("help_type", sa.String(length=80), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("credential_note", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("reviewed_by_user_id", sa.String(), nullable=True),
        sa.Column("review_reason", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["applicant_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_issue_help_applications_applicant_user_id"),
        "issue_help_applications",
        ["applicant_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_applications_created_at"),
        "issue_help_applications",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_applications_help_type"),
        "issue_help_applications",
        ["help_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_applications_issue_id"),
        "issue_help_applications",
        ["issue_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_applications_reviewed_by_user_id"),
        "issue_help_applications",
        ["reviewed_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_applications_status"),
        "issue_help_applications",
        ["status"],
        unique=False,
    )

    op.create_table(
        "issue_help_assignments",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("issue_id", sa.String(), nullable=False),
        sa.Column("helper_user_id", sa.String(), nullable=False),
        sa.Column("help_type", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("assigned_by_user_id", sa.String(), nullable=True),
        sa.Column("source_application_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_by_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["helper_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"]),
        sa.ForeignKeyConstraint(["source_application_id"], ["issue_help_applications.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "issue_id",
            "helper_user_id",
            "help_type",
            name="uq_issue_help_assignments_issue_helper_type",
        ),
    )
    op.create_index(
        op.f("ix_issue_help_assignments_assigned_by_user_id"),
        "issue_help_assignments",
        ["assigned_by_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_created_at"),
        "issue_help_assignments",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_help_type"),
        "issue_help_assignments",
        ["help_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_helper_user_id"),
        "issue_help_assignments",
        ["helper_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_issue_id"),
        "issue_help_assignments",
        ["issue_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_source_application_id"),
        "issue_help_assignments",
        ["source_application_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_issue_help_assignments_status"),
        "issue_help_assignments",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_issue_help_assignments_status"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_source_application_id"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_issue_id"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_helper_user_id"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_help_type"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_created_at"),
        table_name="issue_help_assignments",
    )
    op.drop_index(
        op.f("ix_issue_help_assignments_assigned_by_user_id"),
        table_name="issue_help_assignments",
    )
    op.drop_table("issue_help_assignments")

    op.drop_index(
        op.f("ix_issue_help_applications_status"),
        table_name="issue_help_applications",
    )
    op.drop_index(
        op.f("ix_issue_help_applications_reviewed_by_user_id"),
        table_name="issue_help_applications",
    )
    op.drop_index(
        op.f("ix_issue_help_applications_issue_id"),
        table_name="issue_help_applications",
    )
    op.drop_index(
        op.f("ix_issue_help_applications_help_type"),
        table_name="issue_help_applications",
    )
    op.drop_index(
        op.f("ix_issue_help_applications_created_at"),
        table_name="issue_help_applications",
    )
    op.drop_index(
        op.f("ix_issue_help_applications_applicant_user_id"),
        table_name="issue_help_applications",
    )
    op.drop_table("issue_help_applications")
