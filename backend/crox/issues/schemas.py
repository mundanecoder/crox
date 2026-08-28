from datetime import datetime

from pydantic import BaseModel, ConfigDict

from crox.issues.models import IssueStatus


class IssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_issue_request_id: str | None
    creator_user_id: str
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
    status: IssueStatus
    created_at: datetime
    updated_at: datetime
