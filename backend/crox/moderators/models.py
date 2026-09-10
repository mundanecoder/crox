from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class ModeratorInvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED_PENDING_REVIEW = "accepted_pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ModeratorAssignmentStatus(StrEnum):
    ACTIVE = "active"
    REMOVED = "removed"


class ModeratorAction(StrEnum):
    CREATE_ISSUE_REQUESTS = "create_issue_requests"
    REVIEW_ISSUE_REQUESTS = "review_issue_requests"


class ModeratorInvitation(Base):
    __tablename__ = "moderator_invitations"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    invited_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    invited_by_admin_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    allowed_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    invitation_reason: Mapped[str] = mapped_column(Text, default="")
    admin_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ModeratorInvitationStatus] = mapped_column(
        String(40), default=ModeratorInvitationStatus.PENDING.value, index=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    accepted_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acceptance_full_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    acceptance_location: Mapped[str | None] = mapped_column(String(160), nullable=True)
    acceptance_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    acceptance_experience: Mapped[str | None] = mapped_column(Text, nullable=True)
    acceptance_affiliation: Mapped[str | None] = mapped_column(Text, nullable=True)
    conflict_of_interest: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_admin_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class ModeratorAssignment(Base):
    __tablename__ = "moderator_assignments"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    assigned_by_admin_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    source_invitation_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("moderator_invitations.id"), nullable=True, index=True
    )
    state: Mapped[str] = mapped_column(String(80), index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    allowed_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[ModeratorAssignmentStatus] = mapped_column(
        String(40), default=ModeratorAssignmentStatus.ACTIVE.value, index=True
    )
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
