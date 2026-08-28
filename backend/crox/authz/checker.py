from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.exceptions import PermissionDeniedError
from crox.authz.features import AuthzAction, AuthzFeature
from crox.authz.policy import DEFAULT_ROLE_PERMISSIONS
from crox.authz.repository import RolePermissionRepository


ROLE_PERMISSIONS = DEFAULT_ROLE_PERMISSIONS


def can(
    actor: ActorContext,
    feature: AuthzFeature,
    action: AuthzAction,
    db: Session | None = None,
) -> bool:
    if not actor.is_active or actor.is_banned:
        return False
    if db is not None:
        return RolePermissionRepository(db).role_has_permission(
            actor.platform_role, feature, action
        )
    return (feature, action) in ROLE_PERMISSIONS[actor.platform_role]


def check_permission(
    actor: ActorContext,
    feature: AuthzFeature,
    action: AuthzAction,
    db: Session | None = None,
) -> None:
    if not can(actor, feature, action, db):
        raise PermissionDeniedError(feature.value, action.value)
