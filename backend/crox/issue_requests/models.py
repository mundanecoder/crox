from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class IssueRequestStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    DUPLICATE_REDIRECTED = "duplicate_redirected"


class DuplicateCheckStatus(StrEnum):
    NOT_CHECKED = "not_checked"
    CLEAR = "clear"
    POSSIBLE_DUPLICATE = "possible_duplicate"


class IssueRequestAttachmentType(StrEnum):
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    OTHER = "other"


class IssueRequestAttachmentStatus(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class IssueRequest(Base):
    __tablename__ = "issue_requests"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    creator_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(80), index=True)
    scope: Mapped[str] = mapped_column(String(40), index=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    location: Mapped[str] = mapped_column(String(160))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    show_creator_name: Mapped[bool] = mapped_column(Boolean, default=False)
    requested_help_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    approved_help_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    duplicate_check_status: Mapped[DuplicateCheckStatus] = mapped_column(
        String(40), default=DuplicateCheckStatus.NOT_CHECKED.value, index=True
    )
    duplicate_filter_bits: Mapped[str | None] = mapped_column(String(128), nullable=True)
    possible_duplicate_issue_request_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    duplicate_of_issue_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issues.id"), nullable=True, index=True
    )
    duplicate_redirected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[IssueRequestStatus] = mapped_column(
        String(40), default=IssueRequestStatus.SUBMITTED.value, index=True
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    assigned_reviewer_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    pending_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    pending_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_topic: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_scope: Mapped[str | None] = mapped_column(String(40), nullable=True)
    pending_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_district: Mapped[str | None] = mapped_column(String(80), nullable=True)
    pending_location: Mapped[str | None] = mapped_column(String(160), nullable=True)
    pending_latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    pending_longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    pending_evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    pending_show_creator_name: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    pending_requested_help_types: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True
    )
    pending_duplicate_check_status: Mapped[DuplicateCheckStatus | None] = mapped_column(
        String(40), nullable=True
    )
    pending_duplicate_filter_bits: Mapped[str | None] = mapped_column(
        String(128), nullable=True
    )
    pending_possible_duplicate_issue_request_id: Mapped[str | None] = mapped_column(
        String, nullable=True, index=True
    )
    pending_update_created_at: Mapped[datetime | None] = mapped_column(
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


class IssueRequestAttachment(Base):
    __tablename__ = "issue_request_attachments"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_request_id: Mapped[str] = mapped_column(
        String, ForeignKey("issue_requests.id"), index=True
    )
    uploader_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    attachment_type: Mapped[IssueRequestAttachmentType] = mapped_column(String(40), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(160))
    size_bytes: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    support_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[IssueRequestAttachmentStatus] = mapped_column(
        String(40), default=IssueRequestAttachmentStatus.SUBMITTED.value, index=True
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
