"""create profile contact requests

Revision ID: 20260831_0027
Revises: 20260831_0026
Create Date: 2026-08-31 23:55:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260831_0027"
down_revision: str | Sequence[str] | None = "20260831_0026"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "profile_contact_requests",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("requester_user_id", sa.String(), nullable=False),
        sa.Column("recipient_user_id", sa.String(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["requester_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "requester_user_id",
            "recipient_user_id",
            "status",
            name="uq_profile_contact_request_open_status",
        ),
    )
    op.create_index(
        op.f("ix_profile_contact_requests_requester_user_id"),
        "profile_contact_requests",
        ["requester_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_profile_contact_requests_recipient_user_id"),
        "profile_contact_requests",
        ["recipient_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_profile_contact_requests_status"),
        "profile_contact_requests",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_profile_contact_requests_created_at"),
        "profile_contact_requests",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_profile_contact_requests_created_at"),
        table_name="profile_contact_requests",
    )
    op.drop_index(
        op.f("ix_profile_contact_requests_status"),
        table_name="profile_contact_requests",
    )
    op.drop_index(
        op.f("ix_profile_contact_requests_recipient_user_id"),
        table_name="profile_contact_requests",
    )
    op.drop_index(
        op.f("ix_profile_contact_requests_requester_user_id"),
        table_name="profile_contact_requests",
    )
    op.drop_table("profile_contact_requests")
