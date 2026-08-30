from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from svix.webhooks import WebhookVerificationError

from crox.core.database import get_db
from crox.users.service import UserService
from crox.webhooks.clerk import (
    clerk_user_avatar_url,
    clerk_user_display_name,
    clerk_user_email,
    verify_clerk_webhook,
)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/clerk", status_code=status.HTTP_202_ACCEPTED)
async def handle_clerk_webhook(
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    payload = await request.body()
    headers = {key: value for key, value in request.headers.items()}
    settings = request.app.state.settings

    try:
        event = verify_clerk_webhook(
            payload=payload,
            headers=headers,
            webhook_secret=settings.clerk_webhook_secret,
        )
    except WebhookVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Clerk webhook signature.",
        ) from exc

    event_type = event.get("type")
    data = event.get("data") or {}
    clerk_user_id = data.get("id")
    if event_type in {"user.created", "user.updated", "user.deleted"} and not isinstance(
        clerk_user_id, str
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Clerk webhook user id is missing.",
        )

    user_service = UserService(db, settings=settings)
    if event_type in {"user.created", "user.updated"}:
        user_service.upsert_clerk_webhook_user(
            clerk_user_id=clerk_user_id,
            email=clerk_user_email(data),
            display_name=clerk_user_display_name(data),
            avatar_url=clerk_user_avatar_url(data),
        )
    elif event_type == "user.deleted":
        user_service.delete_clerk_webhook_user(clerk_user_id=clerk_user_id)

    return {"status": "accepted"}
