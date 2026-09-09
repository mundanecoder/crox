from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import get_actor_context
from crox.core.database import get_db
from crox.moderators.schemas import (
    ModeratorInvitationAccept,
    ModeratorInvitationResponse,
)
from crox.moderators.service import ModeratorService

router = APIRouter(prefix="/moderator-invitations", tags=["moderator-invitations"])


@router.get("/{token}", response_model=ModeratorInvitationResponse)
def get_moderator_invitation(
    token: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
):
    return ModeratorService(db).get_invitation_for_actor(token=token, actor=actor)


@router.post("/{token}/accept", response_model=ModeratorInvitationResponse)
def accept_moderator_invitation(
    token: str,
    payload: ModeratorInvitationAccept,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
):
    return ModeratorService(db).accept_invitation(
        token=token,
        actor=actor,
        payload=payload,
    )
