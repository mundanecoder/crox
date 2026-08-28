from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import require_permission
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.issue_requests.schemas import (
    IssueRequestAssignment,
    IssueRequestCreate,
    IssueRequestPageResponse,
    IssueRequestResponse,
    IssueRequestReview,
    IssueRequestReviewerResponse,
)
from crox.issue_requests.service import IssueRequestService
from crox.issue_requests.models import DuplicateCheckStatus

router = APIRouter(prefix="/issue-requests", tags=["issue-requests"])


@router.post(
    "",
    response_model=IssueRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_request(
    payload: IssueRequestCreate,
    actor: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE)
    ),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).create_for_actor(actor, payload)


@router.get("/mine", response_model=list[IssueRequestResponse])
def list_my_issue_requests(
    actor: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_OWN)
    ),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).list_for_actor(actor)


@router.get("/review-queue", response_model=IssueRequestPageResponse)
def list_issue_request_review_queue(
    actor: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_QUEUE)
    ),
    db: Session = Depends(get_db),
    search: str | None = Query(default=None, max_length=100),
    assigned_to: Literal["all", "me", "unassigned"] = "all",
    duplicate_check_status: DuplicateCheckStatus | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueRequestPageResponse:
    items, total = IssueRequestService(db).list_review_queue(
        limit=limit,
        offset=offset,
        actor=actor,
        search=search,
        assigned_to=assigned_to,
        duplicate_check_status=duplicate_check_status,
    )
    return IssueRequestPageResponse(
        items=[IssueRequestResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/reviewers", response_model=list[IssueRequestReviewerResponse])
def list_issue_request_reviewers(
    _: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.ASSIGN_REVIEWER)
    ),
    db: Session = Depends(get_db),
) -> list[IssueRequestReviewerResponse]:
    return [
        IssueRequestReviewerResponse.model_validate(reviewer)
        for reviewer in IssueRequestService(db).list_reviewers()
    ]


@router.patch("/{issue_request_id}/assignment", response_model=IssueRequestResponse)
def assign_issue_request_reviewer(
    issue_request_id: str,
    payload: IssueRequestAssignment,
    actor: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.ASSIGN_REVIEWER)
    ),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).assign_reviewer(
        issue_request_id=issue_request_id,
        actor=actor,
        payload=payload,
    )


@router.patch("/{issue_request_id}/review", response_model=IssueRequestResponse)
def review_issue_request(
    issue_request_id: str,
    payload: IssueRequestReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).review(
        issue_request_id=issue_request_id,
        reviewer=actor,
        payload=payload,
    )
