from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base
from crox.issue_requests.models import (
    IssueClipPolicy,
    IssueCommentPolicy,
    IssueCreatorIdentityPolicy,
    IssueEvidencePolicy,
    IssueOwnershipMode,
    IssueRequestType,
    IssueUrgencyLevel,
    RoomIntent,
    RoomType,
)


class IssueStatus(StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    ARCHIVED = "archived"


class IssueCommentStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    VISIBLE = "visible"
    REJECTED = "rejected"
    HIDDEN = "hidden"
    DELETED = "deleted"


class IssueChallengeStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class IssueHelpApplicationStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class IssueHelpAssignmentStatus(StrEnum):
    ACTIVE = "active"
    REMOVED = "removed"


class IssueSignalType(StrEnum):
    ACCURATE = "accurate"
    SAW_LOCALLY = "saw_locally"
    WRONG_LOCATION = "wrong_location"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"
    MIGHT_BE_FALSE = "might_be_false"
    DUPLICATE = "duplicate"
    SENSITIVE_OR_PRIVATE = "sensitive_or_private"


class IssueVideoUpdateStatus(StrEnum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    MODERATING = "moderating"
    PUBLISHED = "published"
    REVIEW_REQUIRED = "review_required"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    HIDDEN = "hidden"
    DELETED = "deleted"
    PROCESSING_FAILED = "processing_failed"


class IssueVideoUpdateReportReason(StrEnum):
    FALSE_OR_MISLEADING = "false_or_misleading"
    WRONG_ISSUE = "wrong_issue"
    SENSITIVE_OR_PRIVATE = "sensitive_or_private"
    HARASSMENT_OR_ABUSE = "harassment_or_abuse"
    SPAM = "spam"
    OTHER = "other"


class IssueContentReportStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    DISMISSED = "dismissed"
    ACTIONED = "actioned"


class IssueReport(Base):
    __tablename__ = "issue_reports"
    __table_args__ = (
        UniqueConstraint(
            "issue_id",
            "reporter_user_id",
            name="uq_issue_reports_issue_reporter",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    reporter_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    reason: Mapped[IssueVideoUpdateReportReason] = mapped_column(
        String(80), index=True
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[IssueContentReportStatus] = mapped_column(
        String(40), default=IssueContentReportStatus.PENDING_REVIEW.value, index=True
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueCommentReport(Base):
    __tablename__ = "issue_comment_reports"
    __table_args__ = (
        UniqueConstraint(
            "comment_id",
            "reporter_user_id",
            name="uq_issue_comment_reports_comment_reporter",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    comment_id: Mapped[str] = mapped_column(
        String, ForeignKey("issue_comments.id"), index=True
    )
    reporter_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    reason: Mapped[IssueVideoUpdateReportReason] = mapped_column(
        String(80), index=True
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[IssueContentReportStatus] = mapped_column(
        String(40), default=IssueContentReportStatus.PENDING_REVIEW.value, index=True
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    source_issue_request_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issue_requests.id"), nullable=True, unique=True, index=True
    )
    creator_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    approved_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(80), index=True)
    room_type: Mapped[RoomType] = mapped_column(
        String(40), default=RoomType.ISSUE.value, index=True
    )
    room_intent: Mapped[RoomIntent] = mapped_column(
        String(40), default=RoomIntent.ACTION_NEEDED.value, index=True
    )
    issue_type: Mapped[IssueRequestType | None] = mapped_column(
        String(80), nullable=True, index=True
    )
    short_summary: Mapped[str | None] = mapped_column(String(220), nullable=True)
    urgency_level: Mapped[IssueUrgencyLevel | None] = mapped_column(
        String(40), nullable=True, index=True
    )
    why_now: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_interest_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ownership_mode: Mapped[IssueOwnershipMode] = mapped_column(
        String(40), default=IssueOwnershipMode.PUBLIC_ISSUE.value, index=True
    )
    comments_policy: Mapped[IssueCommentPolicy] = mapped_column(
        String(40), default=IssueCommentPolicy.PUBLIC_OPEN.value
    )
    evidence_policy: Mapped[IssueEvidencePolicy] = mapped_column(
        String(40), default=IssueEvidencePolicy.APPROVED_CONTRIBUTORS.value
    )
    clips_policy: Mapped[IssueClipPolicy] = mapped_column(
        String(40), default=IssueClipPolicy.APPROVED_CONTRIBUTORS.value
    )
    creator_identity_policy: Mapped[IssueCreatorIdentityPolicy] = mapped_column(
        String(40), default=IssueCreatorIdentityPolicy.SHOW_CREATOR.value
    )
    affected_groups: Mapped[list[str]] = mapped_column(JSON, default=list)
    affected_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact_started_at: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    responsible_parties: Mapped[list[str]] = mapped_column(JSON, default=list)
    prior_complaint_reference: Mapped[str | None] = mapped_column(
        String(220), nullable=True
    )
    official_document_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    desired_outcomes: Mapped[list[str]] = mapped_column(JSON, default=list)
    first_public_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    supporting_links: Mapped[list[str]] = mapped_column(JSON, default=list)
    scope: Mapped[str] = mapped_column(String(40), index=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    location: Mapped[str] = mapped_column(String(160))
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    show_creator_name: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_help_types: Mapped[list[str]] = mapped_column(JSON, default=list)
    primary_image_storage_key: Mapped[str | None] = mapped_column(
        String(512), nullable=True, index=True
    )
    primary_image_file_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    primary_image_content_type: Mapped[str | None] = mapped_column(
        String(160), nullable=True
    )
    watcher_count: Mapped[int] = mapped_column(Integer, default=0)
    affected_count: Mapped[int] = mapped_column(Integer, default=0)
    signal_window_ends_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    status: Mapped[IssueStatus] = mapped_column(
        String(40), default=IssueStatus.OPEN.value, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueRoomWatch(Base):
    __tablename__ = "issue_room_watches"
    __table_args__ = (
        UniqueConstraint("issue_id", "user_id", name="uq_issue_room_watches_issue_user"),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class IssueRoomAffectedMarker(Base):
    __tablename__ = "issue_room_affected_markers"
    __table_args__ = (
        UniqueConstraint(
            "issue_id",
            "user_id",
            name="uq_issue_room_affected_markers_issue_user",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class IssueSignal(Base):
    __tablename__ = "issue_signals"
    __table_args__ = (
        UniqueConstraint("issue_id", "user_id", name="uq_issue_signals_issue_user"),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    signal_type: Mapped[IssueSignalType] = mapped_column(String(80), index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueVideoUpdate(Base):
    __tablename__ = "issue_video_updates"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    creator_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    caption: Mapped[str] = mapped_column(Text, default="")
    video_storage_key: Mapped[str] = mapped_column(String(512), index=True)
    raw_object_key: Mapped[str | None] = mapped_column(String(512), nullable=True, index=True)
    processed_object_key: Mapped[str | None] = mapped_column(
        String(512), nullable=True, index=True
    )
    thumbnail_object_key: Mapped[str | None] = mapped_column(
        String(512), nullable=True
    )
    safety_frame_object_keys: Mapped[list[str]] = mapped_column(JSON, default=list)
    cdn_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    video_file_name: Mapped[str] = mapped_column(String(255))
    video_content_type: Mapped[str] = mapped_column(String(160))
    video_size_bytes: Mapped[int] = mapped_column(Integer)
    source_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processed_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    video_width: Mapped[int] = mapped_column(Integer)
    video_height: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[IssueVideoUpdateStatus] = mapped_column(
        String(40), default=IssueVideoUpdateStatus.UPLOADING.value, index=True
    )
    moderation_status: Mapped[str | None] = mapped_column(
        String(40), nullable=True, index=True
    )
    moderation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    review_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    report_escalated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    report_escalation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    report_escalation_count: Mapped[int] = mapped_column(Integer, default=0)
    published_at: Mapped[datetime | None] = mapped_column(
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


class IssueVideoUpdateReport(Base):
    __tablename__ = "issue_video_update_reports"
    __table_args__ = (
        UniqueConstraint(
            "video_update_id",
            "reporter_user_id",
            name="uq_issue_video_update_reports_update_reporter",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    video_update_id: Mapped[str] = mapped_column(
        String, ForeignKey("issue_video_updates.id"), index=True
    )
    reporter_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    reason: Mapped[IssueVideoUpdateReportReason] = mapped_column(String(80), index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[IssueContentReportStatus] = mapped_column(
        String(40), default=IssueContentReportStatus.PENDING_REVIEW.value, index=True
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueEvidenceSupport(Base):
    __tablename__ = "issue_evidence_supports"
    __table_args__ = (
        UniqueConstraint(
            "attachment_id",
            "user_id",
            name="uq_issue_evidence_supports_attachment_user",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    attachment_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("issue_request_attachments.id"),
        index=True,
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class IssueComment(Base):
    __tablename__ = "issue_comments"
    __table_args__ = (
        UniqueConstraint(
            "author_user_id",
            "idempotency_key",
            name="uq_issue_comments_author_idempotency",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    author_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    parent_comment_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issue_comments.id"), nullable=True, index=True
    )
    body: Mapped[str] = mapped_column(Text)
    idempotency_key: Mapped[str] = mapped_column(
        String(100), default=lambda: f"legacy-{uuid4()}"
    )
    request_fingerprint: Mapped[str] = mapped_column(
        String(64), default=lambda: uuid4().hex
    )
    status: Mapped[IssueCommentStatus] = mapped_column(
        String(40), default=IssueCommentStatus.PENDING_REVIEW.value, index=True
    )
    support_count: Mapped[int] = mapped_column(Integer, default=0)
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueCommentSupport(Base):
    __tablename__ = "issue_comment_supports"
    __table_args__ = (
        UniqueConstraint(
            "comment_id",
            "user_id",
            name="uq_issue_comment_supports_comment_user",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    comment_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("issue_comments.id"),
        index=True,
    )
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class IssueChallenge(Base):
    __tablename__ = "issue_challenges"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    challenger_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    reason: Mapped[str] = mapped_column(String(80), index=True)
    details: Mapped[str] = mapped_column(Text)
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[IssueChallengeStatus] = mapped_column(
        String(40), default=IssueChallengeStatus.PENDING_REVIEW.value, index=True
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueHelpApplication(Base):
    __tablename__ = "issue_help_applications"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    applicant_user_id: Mapped[str] = mapped_column(
        String, ForeignKey("users.id"), index=True
    )
    help_type: Mapped[str] = mapped_column(String(80), index=True)
    note: Mapped[str] = mapped_column(Text)
    credential_note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[IssueHelpApplicationStatus] = mapped_column(
        String(40), default=IssueHelpApplicationStatus.PENDING_REVIEW.value, index=True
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class IssueHelpAssignment(Base):
    __tablename__ = "issue_help_assignments"
    __table_args__ = (
        UniqueConstraint(
            "issue_id",
            "helper_user_id",
            "help_type",
            name="uq_issue_help_assignments_issue_helper_type",
        ),
    )

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    issue_id: Mapped[str] = mapped_column(String, ForeignKey("issues.id"), index=True)
    helper_user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), index=True)
    help_type: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[IssueHelpAssignmentStatus] = mapped_column(
        String(40), default=IssueHelpAssignmentStatus.ACTIVE.value, index=True
    )
    assigned_by_user_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("users.id"), nullable=True, index=True
    )
    source_application_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("issue_help_applications.id"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
