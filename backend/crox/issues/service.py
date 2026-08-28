import re

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.issue_requests.models import IssueRequest
from crox.issues.models import Issue
from crox.issues.repository import IssueRepository


class IssueService:
    def __init__(self, db: Session) -> None:
        self._repository = IssueRepository(db)

    def list_published(self) -> list[Issue]:
        return self._repository.list_published()

    def get_by_slug(self, slug: str) -> Issue:
        issue = self._repository.get_by_slug(slug)
        if issue is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue not found.",
            )
        return issue

    def publish_from_issue_request(
        self,
        *,
        issue_request: IssueRequest,
        reviewer: ActorContext,
    ) -> Issue:
        existing_issue = self._repository.get_by_source_issue_request_id(
            issue_request.id
        )
        if existing_issue is not None:
            return existing_issue

        return self._repository.create_from_issue_request(
            issue_request=issue_request,
            approved_by_user_id=reviewer.user_id,
            slug=self._unique_slug(issue_request.title),
        )

    def _unique_slug(self, title: str) -> str:
        base_slug = slugify(title)
        candidate = base_slug
        suffix = 2

        while self._repository.slug_exists(candidate):
            candidate = f"{base_slug}-{suffix}"
            suffix += 1

        return candidate


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "issue"
