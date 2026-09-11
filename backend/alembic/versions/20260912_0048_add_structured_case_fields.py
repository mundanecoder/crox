"""add structured case fields

Revision ID: 20260912_0048
Revises: 20260912_0047
Create Date: 2026-09-12 02:10:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "20260912_0048"
down_revision: str | Sequence[str] | None = "20260912_0047"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table_name in ("issue_requests", "issues"):
        op.add_column(
            table_name,
            sa.Column("affected_groups", sa.JSON(), nullable=True),
        )
        op.add_column(table_name, sa.Column("affected_scope", sa.Text(), nullable=True))
        op.add_column(
            table_name,
            sa.Column("impact_started_at", sa.String(length=120), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("is_recurring", sa.Boolean(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("responsible_parties", sa.JSON(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("prior_complaint_reference", sa.String(length=220), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("official_document_note", sa.Text(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("desired_outcomes", sa.JSON(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("first_public_action", sa.Text(), nullable=True),
        )
        op.add_column(
            table_name,
            sa.Column("supporting_links", sa.JSON(), nullable=True),
        )

    op.add_column(
        "issue_requests",
        sa.Column("pending_affected_groups", sa.JSON(), nullable=True),
    )
    op.add_column(
        "issue_requests", sa.Column("pending_affected_scope", sa.Text(), nullable=True)
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_impact_started_at", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "issue_requests", sa.Column("pending_is_recurring", sa.Boolean(), nullable=True)
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_responsible_parties", sa.JSON(), nullable=True),
    )
    op.add_column(
        "issue_requests",
        sa.Column(
            "pending_prior_complaint_reference",
            sa.String(length=220),
            nullable=True,
        ),
    )
    op.add_column(
        "issue_requests",
        sa.Column("pending_official_document_note", sa.Text(), nullable=True),
    )
    op.add_column(
        "issue_requests", sa.Column("pending_desired_outcomes", sa.JSON(), nullable=True)
    )
    op.add_column(
        "issue_requests", sa.Column("pending_first_public_action", sa.Text(), nullable=True)
    )
    op.add_column(
        "issue_requests", sa.Column("pending_supporting_links", sa.JSON(), nullable=True)
    )


def downgrade() -> None:
    for column_name in (
        "pending_supporting_links",
        "pending_first_public_action",
        "pending_desired_outcomes",
        "pending_official_document_note",
        "pending_prior_complaint_reference",
        "pending_responsible_parties",
        "pending_is_recurring",
        "pending_impact_started_at",
        "pending_affected_scope",
        "pending_affected_groups",
    ):
        op.drop_column("issue_requests", column_name)

    for table_name in ("issues", "issue_requests"):
        for column_name in (
            "supporting_links",
            "first_public_action",
            "desired_outcomes",
            "official_document_note",
            "prior_complaint_reference",
            "responsible_parties",
            "is_recurring",
            "impact_started_at",
            "affected_scope",
            "affected_groups",
        ):
            op.drop_column(table_name, column_name)
