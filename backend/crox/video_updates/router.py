from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import (
    get_actor_context,
    get_unrestricted_actor_context,
    require_permission,
)
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.issues.models import IssueVideoUpdateStatus
from crox.issues.router import video_update_report_response, video_update_response
from crox.issues.schemas import (
    IssueVideoUpdateDelete,
    IssueVideoUpdateFinalize,
    IssueVideoUpdatePageResponse,
    IssueVideoUpdateReportCreate,
    IssueVideoUpdateReportResponse,
    IssueVideoUpdateResponse,
    IssueVideoUpdateReview,
)
from crox.issues.service import IssueService
from crox.storage import StorageSigner

router = APIRouter(prefix="/video-updates", tags=["video-updates"])


def get_storage_signer(request: Request) -> StorageSigner:
    return request.app.state.storage_signer


@router.get("", response_model=IssueVideoUpdatePageResponse)
def list_video_updates(
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> IssueVideoUpdatePageResponse:
    items, total = IssueService(db).list_approved_video_updates(
        limit=limit,
        offset=offset,
    )
    return IssueVideoUpdatePageResponse(
        items=[
            video_update_response(
                video_update=video_update,
                issue=issue,
                creator=creator,
                storage_signer=storage_signer,
                report_count=IssueService(db).count_video_update_reports(video_update.id),
            )
            for video_update, issue, creator in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/moderation/review-queue", response_model=IssueVideoUpdatePageResponse)
def list_video_update_review_queue(
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: IssueVideoUpdateStatus | None = Query(
        default=IssueVideoUpdateStatus.APPROVED,
        alias="status",
    ),
) -> IssueVideoUpdatePageResponse:
    del actor
    issue_service = IssueService(db)
    items, total = issue_service.list_video_update_moderation_queue(
        limit=limit,
        offset=offset,
        status_filter=status_filter,
    )
    return IssueVideoUpdatePageResponse(
        items=[
            video_update_response(
                video_update=video_update,
                issue=issue,
                creator=creator,
                storage_signer=storage_signer,
                report_count=issue_service.count_video_update_reports(video_update.id),
            )
            for video_update, issue, creator in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/my", response_model=IssueVideoUpdatePageResponse)
def list_my_video_updates(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> IssueVideoUpdatePageResponse:
    issue_service = IssueService(db)
    items, total = issue_service.list_my_video_updates(
        actor=actor,
        limit=limit,
        offset=offset,
    )
    return IssueVideoUpdatePageResponse(
        items=[
            video_update_response(
                video_update=video_update,
                issue=issue,
                creator=creator,
                storage_signer=storage_signer,
                report_count=issue_service.count_video_update_reports(video_update.id),
            )
            for video_update, issue, creator in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/moderation/{video_update_id}", response_model=IssueVideoUpdateResponse)
def review_video_update(
    video_update_id: str,
    payload: IssueVideoUpdateReview,
    reviewer: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueVideoUpdateResponse:
    video_update, issue, creator = IssueService(db).review_video_update_for_actor(
        video_update_id=video_update_id,
        reviewer=reviewer,
        payload=payload,
    )
    return video_update_response(
        video_update=video_update,
        issue=issue,
        creator=creator,
        storage_signer=storage_signer,
        report_count=IssueService(db).count_video_update_reports(video_update.id),
    )


@router.delete("/moderation/{video_update_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_video_update(
    video_update_id: str,
    payload: IssueVideoUpdateDelete,
    reviewer: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST,
            AuthzAction.REVIEW_ISSUE_REQUEST,
        )
    ),
    db: Session = Depends(get_db),
) -> None:
    IssueService(db).delete_video_update_for_actor(
        video_update_id=video_update_id,
        reviewer=reviewer,
        payload=payload,
    )


@router.delete("/{video_update_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_video_update(
    video_update_id: str,
    payload: IssueVideoUpdateDelete,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> Response:
    IssueService(db).delete_own_video_update_for_actor(
        video_update_id=video_update_id,
        actor=actor,
        payload=payload,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{video_update_id}/finalize", response_model=IssueVideoUpdateResponse)
def finalize_video_update(
    video_update_id: str,
    payload: IssueVideoUpdateFinalize,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueVideoUpdateResponse:
    video_update, issue, creator = IssueService(db).finalize_video_update_for_actor(
        video_update_id=video_update_id,
        actor=actor,
        payload=payload,
    )
    return video_update_response(
        video_update=video_update,
        issue=issue,
        creator=creator,
        storage_signer=storage_signer,
    )


@router.post(
    "/{video_update_id}/reports",
    response_model=IssueVideoUpdateReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def report_video_update(
    video_update_id: str,
    payload: IssueVideoUpdateReportCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueVideoUpdateReportResponse:
    report, video_update, issue, reporter = IssueService(db).report_video_update_for_actor(
        video_update_id=video_update_id,
        actor=actor,
        payload=payload,
    )
    return video_update_report_response(
        report=report,
        video_update=video_update,
        issue=issue,
        reporter=reporter,
    )
