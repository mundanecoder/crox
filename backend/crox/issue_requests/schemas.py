from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from crox.issue_requests.models import DuplicateCheckStatus, IssueRequestStatus
from crox.users.models import PlatformRole


class IssueRequestCreate(BaseModel):
    title: str = Field(min_length=8, max_length=160)
    description: str = Field(min_length=20, max_length=3000)
    topic: str = Field(min_length=2, max_length=80)
    scope: str = Field(min_length=2, max_length=40)
    location: str = Field(min_length=2, max_length=160)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    evidence_note: str = Field(default="", max_length=1200)


class IssueRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    creator_user_id: str
    title: str
    description: str
    topic: str
    scope: str
    location: str
    latitude: float | None
    longitude: float | None
    evidence_note: str
    duplicate_check_status: DuplicateCheckStatus
    possible_duplicate_issue_request_id: str | None
    status: IssueRequestStatus
    reviewed_by_user_id: str | None
    assigned_reviewer_user_id: str | None
    review_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueRequestPageResponse(BaseModel):
    items: list[IssueRequestResponse]
    total: int
    limit: int
    offset: int


class IssueRequestReview(BaseModel):
    status: IssueRequestStatus
    review_reason: str = Field(default="", max_length=1200)

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "IssueRequestReview":
        if self.status == IssueRequestStatus.REJECTED and not self.review_reason.strip():
            raise ValueError("A rejection reason is required.")
        if self.status == IssueRequestStatus.SUBMITTED:
            raise ValueError("Review status must be approved or rejected.")
        return self


class IssueRequestAssignment(BaseModel):
    assigned_reviewer_user_id: str | None = None


class IssueRequestReviewerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str | None
    display_name: str | None
    platform_role: PlatformRole
