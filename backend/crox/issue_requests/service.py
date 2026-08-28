from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.audit_logs.repository import AuditLogRepository
from crox.authz.context import ActorContext
from crox.duplicates.bloom import (
    IssueDuplicateInput,
    build_issue_bloom_filter,
    is_possible_duplicate,
)
from crox.issue_requests.models import DuplicateCheckStatus, IssueRequestStatus
from crox.issue_requests.repository import IssueRequestRepository
from crox.issue_requests.schemas import (
    IssueRequestAssignment,
    IssueRequestCreate,
    IssueRequestReview,
)
from crox.issues.service import IssueService
from crox.users.models import PlatformRole
from crox.users.repository import UserRepository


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
        actor: ActorContext | None = None,
        search: str | None = None,
        assigned_to: str = "all",
        duplicate_check_status: DuplicateCheckStatus | None = None,
    ):
        assigned_to_user_id = actor.user_id if actor and assigned_to == "me" else None
        return self._repository.list_review_queue_page(
            limit=limit,
            offset=offset,
            search=search,
            assigned_to_user_id=assigned_to_user_id,
            only_unassigned=assigned_to == "unassigned",
            duplicate_check_status=duplicate_check_status,
        )

    def assign_reviewer(
        self,
        *,
        issue_request_id: str,
        actor: ActorContext,
        payload: IssueRequestAssignment,
    ):
        issue_request = self._repository.get_by_id(issue_request_id)
        if issue_request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue request not found.",
            )

        if issue_request.status != IssueRequestStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only submitted issue requests can be assigned.",
            )

        reviewer_id = payload.assigned_reviewer_user_id
        if reviewer_id is not None:
            reviewer = UserRepository(self._repository.db).get_by_id(reviewer_id)
            if reviewer is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reviewer not found.",
                )
            if reviewer.platform_role not in {PlatformRole.MODERATOR, PlatformRole.ADMIN}:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Reviewer must be a moderator or admin.",
                )

        previous_reviewer_id = issue_request.assigned_reviewer_user_id
        issue_request.assigned_reviewer_user_id = reviewer_id
        saved_request = self._repository.save(issue_request)
        AuditLogRepository(self._repository.db).record(
            event_type="issue_request.assignment_changed",
            actor_user_id=actor.user_id,
            target_user_id=reviewer_id,
            metadata_json={
                "issue_request_id": saved_request.id,
                "old_assigned_reviewer_user_id": previous_reviewer_id,
                "new_assigned_reviewer_user_id": reviewer_id,
            },
        )
        return saved_request

    def list_reviewers(self):
        return UserRepository(self._repository.db).list_reviewers()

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
