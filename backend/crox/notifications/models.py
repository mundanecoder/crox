from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class NotificationType(StrEnum):
    ISSUE_REQUEST_SUBMITTED = "issue_request_submitted"
    ISSUE_REQUEST_APPROVED = "issue_request_approved"
    ISSUE_REQUEST_REJECTED = "issue_request_rejected"
    PROFILE_FOLLOWED = "profile_followed"
    PROFILE_CONTACT_REQUESTED = "profile_contact_requested"
    USER_SUSPENDED = "user_suspended"
    USER_BANNED = "user_banned"
    USER_RESTORED = "user_restored"
    REPORTED_CONTENT_HIDDEN = "reported_content_hidden"
    MODERATION_REVIEW_NEEDED = "moderation_review_needed"
    MODERATOR_ACCESS_ASSIGNED = "moderator_access_assigned"
    MODERATOR_INVITATION_RECEIVED = "moderator_invitation_received"
    MODERATOR_INVITATION_ACCEPTED = "moderator_invitation_accepted"
    MODERATOR_INVITATION_REVIEWED = "moderator_invitation_reviewed"


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    notification_type: Mapped[NotificationType] = mapped_column(String(80), index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="")
    href: Mapped[str | None] = mapped_column(String(500), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
