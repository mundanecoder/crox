from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import require_permission
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.issue_requests.schemas import (
    IssueRequestCreate,
    IssueRequestPageResponse,
    IssueRequestResponse,
    IssueRequestReview,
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
    _: ActorContext = Depends(
        require_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.VIEW_QUEUE)
    ),
    db: Session = Depends(get_db),
    search: str | None = Query(default=None, max_length=100),
    topic: str | None = Query(default=None, max_length=80),
    scope: str | None = Query(default=None, max_length=40),
    created_after: datetime | None = None,
    duplicate_check_status: DuplicateCheckStatus | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueRequestPageResponse:
    items, total = IssueRequestService(db).list_review_queue(
        limit=limit,
        offset=offset,
        search=search,
        topic=topic,
        scope=scope,
        created_after=created_after,
        duplicate_check_status=duplicate_check_status,
    )
    return IssueRequestPageResponse(
        items=[IssueRequestResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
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
