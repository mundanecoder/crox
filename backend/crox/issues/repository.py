from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from crox.issue_requests.models import IssueRequest
from crox.issues.models import Issue, IssueStatus


class IssueRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_published(self) -> list[Issue]:
        return list(
            self._db.scalars(
                select(Issue)
                .where(Issue.status == IssueStatus.OPEN)
                .order_by(desc(Issue.created_at))
            )
        )

    def get_by_slug(self, slug: str) -> Issue | None:
        return self._db.scalar(
            select(Issue).where(Issue.slug == slug, Issue.status == IssueStatus.OPEN)
        )

    def get_by_source_issue_request_id(self, issue_request_id: str) -> Issue | None:
        return self._db.scalar(
            select(Issue).where(Issue.source_issue_request_id == issue_request_id)
        )

    def slug_exists(self, slug: str) -> bool:
        return self._db.scalar(select(Issue.id).where(Issue.slug == slug)) is not None

    def create_from_issue_request(
        self,
        *,
        issue_request: IssueRequest,
        approved_by_user_id: str,
        slug: str,
    ) -> Issue:
        issue = Issue(
            source_issue_request_id=issue_request.id,
            creator_user_id=issue_request.creator_user_id,
            approved_by_user_id=approved_by_user_id,
            slug=slug,
            title=issue_request.title,
            description=issue_request.description,
            topic=issue_request.topic,
            scope=issue_request.scope,
            location=issue_request.location,
            latitude=issue_request.latitude,
            longitude=issue_request.longitude,
            evidence_note=issue_request.evidence_note,
            status=IssueStatus.OPEN,
        )
        self._db.add(issue)
        self._db.flush()
        self._db.refresh(issue)
        return issue
