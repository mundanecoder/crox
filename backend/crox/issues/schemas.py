from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from crox.issue_requests.models import IssueRequestAttachmentType
from crox.issue_requests.schemas import normalize_help_types
from crox.issues.models import (
    IssueChallengeStatus,
    IssueCommentStatus,
    IssueHelpApplicationStatus,
    IssueHelpAssignmentStatus,
    IssueStatus,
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
    scope: str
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
    status: IssueStatus
    created_at: datetime
    updated_at: datetime


class IssueEngagementResponse(BaseModel):
    watcher_count: int
    affected_count: int
    is_watching: bool
    is_affected: bool
