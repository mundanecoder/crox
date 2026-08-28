from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.duplicates.bloom import (
    IssueDuplicateInput,
    build_issue_bloom_filter,
    is_possible_duplicate,
)
from crox.issue_requests.models import DuplicateCheckStatus, IssueRequestStatus
from crox.issue_requests.repository import IssueRequestRepository
from crox.issue_requests.schemas import IssueRequestCreate, IssueRequestReview
from crox.issues.service import IssueService


class IssueRequestService:
    def __init__(self, db: Session) -> None:
        self._repository = IssueRequestRepository(db)

    def create_for_actor(self, actor: ActorContext, payload: IssueRequestCreate):
        duplicate_filter_bits = build_issue_bloom_filter(
            IssueDuplicateInput(
                title=payload.title,
                description=payload.description,
                topic=payload.topic,
                scope=payload.scope,
                location=payload.location,
                latitude=payload.latitude,
                longitude=payload.longitude,
            )
        )
        possible_duplicate_issue_request_id = (
            self._find_possible_duplicate_issue_request_id(
                payload=payload,
                duplicate_filter_bits=duplicate_filter_bits,
            )
        )
        duplicate_check_status = (
            DuplicateCheckStatus.POSSIBLE_DUPLICATE
            if possible_duplicate_issue_request_id
            else DuplicateCheckStatus.CLEAR
        )

        return self._repository.create(
            creator_user_id=actor.user_id,
            title=payload.title,
            description=payload.description,
            topic=payload.topic,
            scope=payload.scope,
            location=payload.location,
            latitude=payload.latitude,
            longitude=payload.longitude,
            evidence_note=payload.evidence_note,
            duplicate_check_status=duplicate_check_status,
            duplicate_filter_bits=duplicate_filter_bits,
            possible_duplicate_issue_request_id=possible_duplicate_issue_request_id,
        )

    def list_for_actor(self, actor: ActorContext):
        return self._repository.list_by_creator(actor.user_id)

    def list_review_queue(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        topic: str | None = None,
        scope: str | None = None,
        created_after: datetime | None = None,
        duplicate_check_status: DuplicateCheckStatus | None = None,
    ):
        return self._repository.list_review_queue_page(
            limit=limit,
            offset=offset,
            search=search,
            topic=topic,
            scope=scope,
            created_after=created_after,
            duplicate_check_status=duplicate_check_status,
        )

    def review(
        self,
        *,
        issue_request_id: str,
        reviewer: ActorContext,
        payload: IssueRequestReview,
    ):
        issue_request = self._repository.get_by_id(issue_request_id)
        if issue_request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue request not found.",
            )

        issue_request.status = IssueRequestStatus(payload.status)
        issue_request.reviewed_by_user_id = reviewer.user_id
        issue_request.review_reason = payload.review_reason.strip() or None
        issue_request.reviewed_at = datetime.now(UTC)
        saved_request = self._repository.save(issue_request)

        if saved_request.status == IssueRequestStatus.APPROVED:
            IssueService(self._repository.db).publish_from_issue_request(
                issue_request=saved_request,
                reviewer=reviewer,
            )

        return saved_request

    def _find_possible_duplicate_issue_request_id(
        self,
        *,
        payload: IssueRequestCreate,
        duplicate_filter_bits: str,
    ) -> str | None:
        candidates = self._repository.list_duplicate_candidates(
            topic=payload.topic,
            scope=payload.scope,
        )
        for candidate in candidates:
            if is_possible_duplicate(
                duplicate_filter_bits,
                candidate.duplicate_filter_bits,
            ):
                return candidate.id
        return None
