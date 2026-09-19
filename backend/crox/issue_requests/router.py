from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import (
    get_actor_context,
    get_unrestricted_actor_context,
    require_permission,
    require_unrestricted_permission,
)
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.issue_requests.schemas import (
    IssueRequestAssignment,
    IssueRequestAttachmentCreate,
    IssueRequestAttachmentDownloadResponse,
    IssueRequestAttachmentForceRemove,
    IssueRequestAttachmentHide,
    IssueRequestAttachmentRemovalApproval,
    IssueRequestAttachmentModeratorResponse,
    IssueRequestAttachmentRemovalDenial,
    IssueRequestAttachmentRemovalRequest,
    IssueRequestAttachmentReplacementCreate,
    IssueRequestAttachmentRestore,
    IssueRequestAttachmentReview,
    IssueRequestAttachmentRequesterResponse,
    IssueRequestAttachmentUpdate,
    IssueRequestAttachmentUploadCreate,
    IssueRequestAttachmentUploadResponse,
    IssueRequestCreate,
    IssueRequestPageResponse,
    IssueRequestResponse,
    IssueRequestReview,
    IssueRequestReviewerResponse,
    IssueRequestUpdate,
)
from crox.issue_requests.service import IssueRequestService
from crox.issue_requests.models import DuplicateCheckStatus
from crox.storage import StorageSigner

router = APIRouter(prefix="/issue-requests", tags=["issue-requests"])


def get_storage_signer(request: Request) -> StorageSigner:
    return request.app.state.storage_signer


@router.post(
    "",
    response_model=IssueRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_request(
    payload: IssueRequestCreate,
    actor: ActorContext = Depends(
        require_unrestricted_permission(AuthzFeature.ISSUE_REQUEST, AuthzAction.CREATE)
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
        actor=actor,
        search=search,
        assigned_to=assigned_to,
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


@router.get("/{issue_request_id}", response_model=IssueRequestResponse)
def get_issue_request(
    issue_request_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).get_visible_to_actor(issue_request_id, actor)


@router.patch("/{issue_request_id}", response_model=IssueRequestResponse)
def update_issue_request(
    issue_request_id: str,
    payload: IssueRequestUpdate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
):
    return IssueRequestService(db).update_for_actor(
        issue_request_id=issue_request_id,
        actor=actor,
        payload=payload,
    )


@router.delete("/{issue_request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue_request(
    issue_request_id: str,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> Response:
    IssueRequestService(db).delete_for_actor(
        issue_request_id=issue_request_id,
        actor=actor,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{issue_request_id}/attachments/upload-url",
    response_model=IssueRequestAttachmentUploadResponse,
)
def create_issue_request_attachment_upload_url(
    issue_request_id: str,
    payload: IssueRequestAttachmentUploadCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueRequestAttachmentUploadResponse:
    presigned, storage_key = IssueRequestService(db).create_attachment_upload_url(
        issue_request_id=issue_request_id,
        actor=actor,
        payload=payload,
        storage_signer=storage_signer,
    )
    return IssueRequestAttachmentUploadResponse(
        upload_url=presigned.upload_url,
        method=presigned.method,
        headers=presigned.headers,
        storage_key=storage_key,
        expires_in_seconds=presigned.expires_in_seconds,
    )


@router.post(
    "/{issue_request_id}/attachments",
    response_model=IssueRequestAttachmentRequesterResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_request_attachment(
    issue_request_id: str,
    payload: IssueRequestAttachmentCreate,
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentRequesterResponse:
    service = IssueRequestService(db)
    attachment = service.create_attachment(
        issue_request_id=issue_request_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_requester_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/upload",
    response_model=IssueRequestAttachmentRequesterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_issue_request_attachment(
    issue_request_id: str,
    request: Request,
    file_name: str = Query(min_length=1, max_length=255),
    actor: ActorContext = Depends(get_unrestricted_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueRequestAttachmentRequesterResponse:
    body = await request.body()
    service = IssueRequestService(db)
    attachment = service.upload_attachment(
        issue_request_id=issue_request_id,
        actor=actor,
        file_name=file_name,
        content_type=request.headers.get("content-type", "application/octet-stream"),
        body=body,
        storage_signer=storage_signer,
    )
    return service.attachment_requester_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.get(
    "/{issue_request_id}/attachments",
    response_model=list[IssueRequestAttachmentRequesterResponse],
)
def list_issue_request_attachments(
    issue_request_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[IssueRequestAttachmentRequesterResponse]:
    return IssueRequestService(db).list_attachment_responses_visible_to_actor(
        issue_request_id=issue_request_id,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/download-url",
    response_model=IssueRequestAttachmentDownloadResponse,
)
def create_issue_request_attachment_download_url(
    issue_request_id: str,
    attachment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
    storage_signer: StorageSigner = Depends(get_storage_signer),
) -> IssueRequestAttachmentDownloadResponse:
    download_url = IssueRequestService(db).create_attachment_download_url(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        storage_signer=storage_signer,
    )
    return IssueRequestAttachmentDownloadResponse(
        download_url=download_url,
        expires_in_seconds=900,
    )


@router.patch(
    "/{issue_request_id}/attachments/{attachment_id}",
    response_model=IssueRequestAttachmentRequesterResponse,
)
def update_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentUpdate,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentRequesterResponse:
    service = IssueRequestService(db)
    attachment = service.update_attachment_for_actor(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_requester_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.delete(
    "/{issue_request_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> Response:
    IssueRequestService(db).cancel_attachment_for_actor(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/replacement",
    response_model=IssueRequestAttachmentRequesterResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_issue_request_attachment_replacement(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentReplacementCreate,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentRequesterResponse:
    service = IssueRequestService(db)
    attachment = service.replace_rejected_attachment_for_actor(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_requester_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/request-removal",
    response_model=IssueRequestAttachmentRequesterResponse,
)
def request_issue_request_attachment_removal(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentRemovalRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentRequesterResponse:
    service = IssueRequestService(db)
    attachment = service.request_attachment_removal_for_actor(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_requester_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/deny-removal",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def deny_issue_request_attachment_removal(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentRemovalDenial,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.deny_attachment_removal_for_moderation(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/approve-removal",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def approve_issue_request_attachment_removal(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentRemovalApproval,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.approve_attachment_removal_for_moderation(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/restore",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def restore_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentRestore,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.restore_hidden_attachment_for_moderation(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/force-remove",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def force_remove_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentForceRemove,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.force_remove_attachment_for_admin(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.patch(
    "/{issue_request_id}/attachments/{attachment_id}/review",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def review_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentReview,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.review_attachment(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        reviewer=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


@router.post(
    "/{issue_request_id}/attachments/{attachment_id}/hide",
    response_model=IssueRequestAttachmentModeratorResponse,
)
def hide_issue_request_attachment(
    issue_request_id: str,
    attachment_id: str,
    payload: IssueRequestAttachmentHide,
    actor: ActorContext = Depends(
        require_permission(
            AuthzFeature.ISSUE_REQUEST, AuthzAction.REVIEW_ISSUE_REQUEST
        )
    ),
    db: Session = Depends(get_db),
) -> IssueRequestAttachmentModeratorResponse:
    service = IssueRequestService(db)
    attachment = service.hide_attachment_for_moderation(
        issue_request_id=issue_request_id,
        attachment_id=attachment_id,
        actor=actor,
        payload=payload,
    )
    return service.attachment_moderator_response_for_actor(
        issue_request_id=issue_request_id,
        attachment=attachment,
        actor=actor,
    )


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
