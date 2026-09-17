from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.issue_requests.models import IssueRequestAttachmentType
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
from crox.issue_requests.schemas import normalize_help_types
from crox.issues.models import (
    IssueChallengeStatus,
    IssueCommentStatus,
    IssueContentReportStatus,
    IssueHelpApplicationStatus,
    IssueHelpAssignmentStatus,
    IssueSignalType,
    IssueStatus,
    IssueVideoUpdateReportReason,
    IssueVideoUpdateStatus,
)


class IssueChallengeCreate(BaseModel):
    reason: str = Field(min_length=2, max_length=80)
    details: str = Field(min_length=10, max_length=3000)
    evidence_note: str = Field(default="", max_length=1200)


class IssueChallengeReview(BaseModel):
    status: IssueChallengeStatus
    review_reason: str = Field(default="", max_length=1200)

    @model_validator(mode="after")
    def require_final_challenge_status(self) -> "IssueChallengeReview":
        if self.status == IssueChallengeStatus.PENDING_REVIEW:
            raise ValueError("Challenge review status must be accepted or rejected.")
        if self.status == IssueChallengeStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        return self


class IssueChallengeResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    challenger_user_id: str
    challenger_display_name: str
    challenger_handle: str
    reason: str
    details: str
    evidence_note: str
    status: IssueChallengeStatus
    reviewed_by_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueChallengePageResponse(BaseModel):
    items: list[IssueChallengeResponse]
    total: int
    limit: int
    offset: int


class IssueCommentCreate(BaseModel):
    body: str = Field(min_length=2, max_length=3000)
    parent_comment_id: str | None = None


class IssueCommentReview(BaseModel):
    status: IssueCommentStatus
    review_reason: str = Field(default="", max_length=1200)

    @model_validator(mode="after")
    def require_final_comment_status(self) -> "IssueCommentReview":
        if self.status == IssueCommentStatus.PENDING_REVIEW:
            raise ValueError("Comment review status must be visible, rejected, or hidden.")
        if self.status in {IssueCommentStatus.REJECTED, IssueCommentStatus.HIDDEN} and not self.review_reason.strip():
            raise ValueError("A reason is required when hiding or rejecting a comment.")
        return self


class IssueCommentResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    author_user_id: str
    author_display_name: str
    author_handle: str
    author_avatar_url: str | None = None
    author_role: str
    parent_comment_id: str | None
    body: str
    status: IssueCommentStatus
    support_count: int
    review_reason: str | None
    created_at: datetime
    updated_at: datetime
    replies: list["IssueCommentResponse"] = Field(default_factory=list)


class IssueCommentPageResponse(BaseModel):
    items: list[IssueCommentResponse]
    total: int
    limit: int
    offset: int


class IssuePageResponse(BaseModel):
    items: list["IssueResponse"]
    total: int
    limit: int
    offset: int


class IssueStatusUpdate(BaseModel):
    status: IssueStatus
    reason: str = Field(min_length=5, max_length=1200)

    @model_validator(mode="after")
    def require_supported_status(self) -> "IssueStatusUpdate":
        if self.status not in {IssueStatus.OPEN, IssueStatus.ARCHIVED}:
            raise ValueError("Issue can only be opened or archived from moderation.")
        return self


class IssueRoomPolicyUpdate(BaseModel):
    ownership_mode: IssueOwnershipMode
    comments_policy: IssueCommentPolicy
    evidence_policy: IssueEvidencePolicy
    clips_policy: IssueClipPolicy
    creator_identity_policy: IssueCreatorIdentityPolicy
    reason: str = Field(min_length=5, max_length=1200)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        return value.strip()


class IssueEvidenceResponse(BaseModel):
    id: str
    attachment_type: IssueRequestAttachmentType
    file_name: str
    content_type: str
    size_bytes: int
    support_count: int
    url: str | None
    created_at: datetime


class IssueActivityResponse(BaseModel):
    event_type: str
    label: str
    subject: str | None = None
    actor_display_name: str | None = None
    occurred_at: datetime


class IssueSignalCreate(BaseModel):
    signal_type: IssueSignalType
    message: str | None = Field(default=None, max_length=500)

    @field_validator("message")
    @classmethod
    def strip_optional_message(cls, value: str | None) -> str | None:
        if value is None:
            return None
        text = value.strip()
        return text or None


class IssueSignalResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    signal_type: IssueSignalType
    message: str | None
    user_id: str
    user_display_name: str
    user_handle: str | None
    user_avatar_url: str | None
    created_at: datetime
    updated_at: datetime


class IssueSignalSummaryResponse(BaseModel):
    window_ends_at: datetime
    is_window_open: bool
    my_signal: IssueSignalResponse | None
    counts: dict[IssueSignalType, int]
    recent_signals: list[IssueSignalResponse]


class IssueVideoUpdateUploadCreate(BaseModel):
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=160)
    size_bytes: int = Field(ge=1)


class IssueVideoUpdateUploadResponse(BaseModel):
    video_update_id: str
    upload_url: str
    method: str
    headers: dict[str, str]
    storage_key: str
    expires_in_seconds: int


class IssueVideoUpdateFinalize(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    caption: str = Field(default="", max_length=1200)
    video_width: int = Field(ge=1)
    video_height: int = Field(ge=1)
    duration_seconds: int | None = Field(default=None, ge=1, le=60)

    @field_validator("title", "caption")
    @classmethod
    def strip_video_update_text(cls, value: str) -> str:
        return value.strip()


class IssueVideoUpdateCreate(IssueVideoUpdateFinalize):
    video_storage_key: str = Field(min_length=1, max_length=512)
    video_file_name: str = Field(min_length=1, max_length=255)
    video_content_type: str = Field(min_length=1, max_length=160)
    video_size_bytes: int = Field(ge=1)

    @field_validator("video_storage_key", "video_file_name", "video_content_type")
    @classmethod
    def strip_video_create_text(cls, value: str) -> str:
        return value.strip()


class IssueVideoUpdateResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    issue_location: str
    issue_topic: str
    creator_user_id: str
    creator_display_name: str
    creator_handle: str | None
    creator_avatar_url: str | None
    title: str
    caption: str
    video_file_name: str
    video_content_type: str
    video_size_bytes: int
    raw_object_key: str | None
    processed_object_key: str | None
    thumbnail_object_key: str | None
    safety_frame_object_keys: list[str]
    cdn_url: str | None
    source_size_bytes: int | None
    processed_size_bytes: int | None
    video_width: int
    video_height: int
    duration_seconds: int | None
    video_url: str | None
    status: IssueVideoUpdateStatus
    moderation_status: str | None
    moderation_reason: str | None
    processing_error: str | None
    review_reason: str | None
    published_at: datetime | None
    report_count: int = 0
    report_escalated_at: datetime | None = None
    report_escalation_reason: str | None = None
    report_escalation_count: int = 0
    created_at: datetime
    updated_at: datetime


class IssueVideoUpdatePageResponse(BaseModel):
    items: list[IssueVideoUpdateResponse]
    total: int
    limit: int
    offset: int


class IssueVideoUpdateReportCreate(BaseModel):
    reason: IssueVideoUpdateReportReason
    message: str = Field(default="", max_length=500)

    @field_validator("message")
    @classmethod
    def strip_report_message(cls, value: str) -> str:
        return value.strip()


IssueReportCreate = IssueVideoUpdateReportCreate


class IssueContentReportReview(BaseModel):
    status: IssueContentReportStatus
    review_reason: str = Field(min_length=5, max_length=1200)

    @field_validator("review_reason")
    @classmethod
    def strip_content_report_review_reason(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def require_final_report_status(self) -> "IssueContentReportReview":
        if self.status == IssueContentReportStatus.PENDING_REVIEW:
            raise ValueError("Report review status must be dismissed or actioned.")
        return self


class IssueContentReportTargetAction(BaseModel):
    action: Literal["hide", "restore"]
    reason: str = Field(min_length=5, max_length=1200)

    @field_validator("reason")
    @classmethod
    def strip_content_report_action_reason(cls, value: str) -> str:
        return value.strip()


class IssueContentReportResponse(BaseModel):
    id: str
    target_type: str
    target_id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    target_title: str
    target_excerpt: str
    target_status: str
    safety_frame_object_keys: list[str] = Field(default_factory=list)
    safety_frame_urls: list[str] = Field(default_factory=list)
    reporter_user_id: str
    reporter_display_name: str
    reporter_email: str | None
    reason: IssueVideoUpdateReportReason
    message: str | None
    status: IssueContentReportStatus
    created_at: datetime
    updated_at: datetime
    reviewed_by_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None


class IssueContentReportPageResponse(BaseModel):
    items: list[IssueContentReportResponse]
    total: int
    limit: int
    offset: int


class IssueReportResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    reporter_user_id: str
    reporter_display_name: str
    reason: IssueVideoUpdateReportReason
    message: str | None
    created_at: datetime
    updated_at: datetime


class IssueCommentReportResponse(BaseModel):
    id: str
    comment_id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    reporter_user_id: str
    reporter_display_name: str
    reason: IssueVideoUpdateReportReason
    message: str | None
    created_at: datetime
    updated_at: datetime


class IssueVideoUpdateReportResponse(BaseModel):
    id: str
    video_update_id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    reporter_user_id: str
    reporter_display_name: str
    reason: IssueVideoUpdateReportReason
    message: str | None
    created_at: datetime
    updated_at: datetime


class IssueVideoUpdateReview(BaseModel):
    status: IssueVideoUpdateStatus
    review_reason: str = Field(default="", max_length=1200)

    @field_validator("review_reason")
    @classmethod
    def strip_review_reason(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def require_final_video_status(self) -> "IssueVideoUpdateReview":
        if self.status in {
            IssueVideoUpdateStatus.UPLOADING,
            IssueVideoUpdateStatus.PROCESSING,
            IssueVideoUpdateStatus.MODERATING,
            IssueVideoUpdateStatus.REVIEW_REQUIRED,
            IssueVideoUpdateStatus.SUBMITTED,
            IssueVideoUpdateStatus.PROCESSING_FAILED,
        }:
            raise ValueError("Video update review status must be published, approved, rejected, or hidden.")
        if self.status in {
            IssueVideoUpdateStatus.REJECTED,
            IssueVideoUpdateStatus.HIDDEN,
        } and not self.review_reason:
            raise ValueError("A structured reason is required.")
        return self


class IssueVideoUpdateDelete(BaseModel):
    reason: str = Field(min_length=5, max_length=1200)

    @field_validator("reason")
    @classmethod
    def strip_delete_reason(cls, value: str) -> str:
        return value.strip()


class IssueHelpApplicationCreate(BaseModel):
    help_type: str
    note: str = Field(min_length=10, max_length=1200)
    credential_note: str = Field(default="", max_length=1200)

    @field_validator("help_type")
    @classmethod
    def validate_help_type(cls, value: str) -> str:
        return normalize_help_types([value])[0]


class IssueHelpApplicationReview(BaseModel):
    status: IssueHelpApplicationStatus
    review_reason: str = Field(default="", max_length=1200)

    @model_validator(mode="after")
    def require_final_application_status(self) -> "IssueHelpApplicationReview":
        if self.status == IssueHelpApplicationStatus.PENDING_REVIEW:
            raise ValueError("Help application review status must be approved or rejected.")
        if self.status == IssueHelpApplicationStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        return self


class IssueHelpAssignmentCreate(BaseModel):
    user_id: str = Field(min_length=1)
    help_type: str

    @field_validator("help_type")
    @classmethod
    def validate_help_type(cls, value: str) -> str:
        return normalize_help_types([value])[0]


class IssueHelpAssignmentResponse(BaseModel):
    help_type: str
    user_id: str
    display_name: str
    handle: str
    status: IssueHelpAssignmentStatus


class IssueHelpApplicationResponse(BaseModel):
    id: str
    issue_id: str
    issue_slug: str
    issue_title: str
    applicant_user_id: str
    applicant_display_name: str
    applicant_handle: str
    help_type: str
    note: str
    credential_note: str
    status: IssueHelpApplicationStatus
    reviewed_by_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueHelpApplicationPageResponse(BaseModel):
    items: list[IssueHelpApplicationResponse]
    total: int
    limit: int
    offset: int


class IssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_issue_request_id: str | None
    creator_user_id: str
    creator_display_name: str = "Crox user"
    creator_handle: str = "profile"
    creator_avatar_url: str | None = None
    creator_profile_is_public: bool = False
    approved_by_user_id: str | None
    slug: str
    title: str
    description: str
    topic: str
    room_type: RoomType
    room_intent: RoomIntent
    issue_type: IssueRequestType | None
    short_summary: str | None
    urgency_level: IssueUrgencyLevel | None
    why_now: str | None
    public_interest_reason: str | None
    ownership_mode: IssueOwnershipMode
    comments_policy: IssueCommentPolicy
    evidence_policy: IssueEvidencePolicy
    clips_policy: IssueClipPolicy
    creator_identity_policy: IssueCreatorIdentityPolicy
    affected_groups: list[str] | None = None
    affected_scope: str | None
    impact_started_at: str | None
    is_recurring: bool | None = False
    responsible_parties: list[str] | None = None
    prior_complaint_reference: str | None
    official_document_note: str | None
    desired_outcomes: list[str] | None = None
    first_public_action: str | None
    supporting_links: list[str] | None = None
    scope: str
    state: str | None
    district: str | None
    location: str
    latitude: float | None
    longitude: float | None
    evidence_note: str
    show_creator_name: bool
    approved_help_types: list[str] = Field(default_factory=list)
    help_assignments: list[IssueHelpAssignmentResponse] = Field(default_factory=list)
    primary_image_file_name: str | None
    primary_image_content_type: str | None
    primary_image_url: str | None = None
    evidence_count: int = 0
    evidence_files: list[IssueEvidenceResponse] = Field(default_factory=list)
    comment_count: int = 0
    comments: list[IssueCommentResponse] = Field(default_factory=list)
    challenge_count: int = 0
    challenges: list[IssueChallengeResponse] = Field(default_factory=list)
    activity_items: list[IssueActivityResponse] = Field(default_factory=list)
    watcher_count: int
    affected_count: int
    signal_window_ends_at: datetime | None
    status: IssueStatus
    created_at: datetime
    updated_at: datetime


class IssueEngagementResponse(BaseModel):
    watcher_count: int
    affected_count: int
    is_watching: bool
    is_affected: bool
