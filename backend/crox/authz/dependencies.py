from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from crox.auth.dependencies import get_current_user
from crox.authz import checker
from crox.authz.context import ActorContext, actor_context_from_user
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.users.models import User


def get_actor_context(current_user: User = Depends(get_current_user)) -> ActorContext:
    return actor_context_from_user(current_user)


def get_unrestricted_actor_context(
    actor: ActorContext = Depends(get_actor_context),
) -> ActorContext:
    if actor.is_active:
        return actor
    if actor.is_banned:
        reason = actor.restriction_reason or "Contact support for details."
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your account is banned from posting. Reason: {reason}",
        )
    suspended_until = (
        actor.suspended_until.isoformat() if actor.suspended_until is not None else "later"
    )
    reason = actor.restriction_reason or "Contact support for details."
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Your account is suspended until {suspended_until}. Reason: {reason}",
    )


def require_permission(
    feature: AuthzFeature, action: AuthzAction
) -> Callable[[ActorContext], ActorContext]:
    def dependency(
        actor: ActorContext = Depends(get_actor_context),
        db: Session = Depends(get_db),
    ) -> ActorContext:
        checker.check_permission(actor, feature, action, db)
        return actor

    return dependency


def require_unrestricted_permission(
    feature: AuthzFeature, action: AuthzAction
) -> Callable[[ActorContext], ActorContext]:
    def dependency(
        actor: ActorContext = Depends(get_unrestricted_actor_context),
        db: Session = Depends(get_db),
    ) -> ActorContext:
        checker.check_permission(actor, feature, action, db)
        return actor

    return dependency


require_moderator = require_permission(
    AuthzFeature.MODERATION, AuthzAction.VIEW_QUEUE
)
require_admin = require_permission(AuthzFeature.ADMIN, AuthzAction.MANAGE_ROLES)
