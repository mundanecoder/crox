from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import get_actor_context
from crox.core.database import get_db
from crox.participation.models import ActionCategory
from crox.participation.schemas import LedgerPage, ParticipationSummary
from crox.participation.service import ParticipationService


router = APIRouter(prefix="/participation", tags=["participation"])


@router.get("/me", response_model=ParticipationSummary)
def get_my_participation(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> ParticipationSummary:
    return ParticipationService(db).get_my_summary(user_id=actor.user_id)


@router.get("/me/ledger", response_model=LedgerPage)
def list_my_participation_ledger(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
    category: ActionCategory | None = None,
    cursor: str | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> LedgerPage:
    start_at = _as_utc(start_at) if start_at is not None else None
    end_at = _as_utc(end_at) if end_at is not None else None
    if start_at is not None and end_at is not None and start_at > end_at:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_at must be before or equal to end_at.",
        )
    try:
        return ParticipationService(db).list_my_history(
            user_id=actor.user_id,
            action_category=category,
            cursor=cursor,
            start_at=start_at,
            end_at=end_at,
            limit=limit,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)