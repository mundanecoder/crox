from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class PlatformRole(StrEnum):
    NORMAL_USER = "normal_user"
    MODERATOR = "moderator"
    SUPER_MODERATOR = "super_moderator"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class ProfileVisibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"


class ProfileContactRequestStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BANNED = "banned"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    clerk_user_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    email: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(length=1200), nullable=True)
    username: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    username_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    state: Mapped[str | None] = mapped_column(String, nullable=True)
    district: Mapped[str | None] = mapped_column(String, nullable=True)
    age_group: Mapped[str | None] = mapped_column(String, nullable=True)
    preferred_languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    interest_topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    participation_intent: Mapped[str | None] = mapped_column(String, nullable=True)
    participation_intents: Mapped[list[str]] = mapped_column(
        JSON, default=list, server_default="[]"
    )
    profession: Mapped[str | None] = mapped_column(String(length=120), nullable=True)
    help_note: Mapped[str | None] = mapped_column(String, nullable=True)
    profile_visibility: Mapped[ProfileVisibility] = mapped_column(
        String, default=ProfileVisibility.PUBLIC.value
    )
    show_display_name_on_profile: Mapped[bool] = mapped_column(Boolean, default=True)
    show_email_on_profile: Mapped[bool] = mapped_column(Boolean, default=False)
    show_location_on_profile: Mapped[bool] = mapped_column(Boolean, default=True)
    show_languages_on_profile: Mapped[bool] = mapped_column(Boolean, default=True)
    show_topics_on_profile: Mapped[bool] = mapped_column(Boolean, default=True)
    show_participation_intent_on_profile: Mapped[bool] = mapped_column(
        Boolean, default=True
    )
    show_help_note_on_profile: Mapped[bool] = mapped_column(Boolean, default=True)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    article_19_comment_acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    platform_role: Mapped[PlatformRole] = mapped_column(
        String, default=PlatformRole.NORMAL_USER.value
    )
    account_status: Mapped[AccountStatus] = mapped_column(
        String(40), default=AccountStatus.ACTIVE.value, index=True
    )
    suspended_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    restriction_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    restriction_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    restricted_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    restricted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    video_upload_paused_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    video_upload_blocked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    video_upload_restriction_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class ProfileFollow(Base):
    __tablename__ = "profile_follows"
    __table_args__ = (
        UniqueConstraint("follower_user_id", "followed_user_id", name="uq_profile_follow_pair"),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    follower_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), nullable=False, index=True
    )
    followed_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ProfileContactRequest(Base):
    __tablename__ = "profile_contact_requests"
    __table_args__ = (
        UniqueConstraint(
            "requester_user_id",
            "recipient_user_id",
            "status",
            name="uq_profile_contact_request_open_status",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    requester_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), nullable=False, index=True
    )
    recipient_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), nullable=False, index=True
    )
    status: Mapped[ProfileContactRequestStatus] = mapped_column(
        String(40), default=ProfileContactRequestStatus.PENDING.value, index=True
    )
    message: Mapped[str | None] = mapped_column(String(length=500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
