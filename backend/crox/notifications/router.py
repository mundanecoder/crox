from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import get_actor_context
from crox.core.database import get_db
from crox.notifications.schemas import NotificationPageResponse, NotificationResponse
from crox.notifications.service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPageResponse)
def list_notifications(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> NotificationPageResponse:
    items, total, unread_count = NotificationService(db).list_for_user(
        user_id=actor.user_id,
        limit=limit,
        offset=offset,
    )
    return NotificationPageResponse(
        items=[NotificationResponse.model_validate(item) for item in items],
        unread_count=unread_count,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> NotificationResponse:
    return NotificationResponse.model_validate(
        NotificationService(db).mark_read_for_user(
            notification_id=notification_id,
            user_id=actor.user_id,
        )
    )


@router.post("/mark-all-read", status_code=status.HTTP_204_NO_CONTENT)
def mark_all_notifications_read(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> Response:
    NotificationService(db).mark_all_read_for_user(user_id=actor.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
