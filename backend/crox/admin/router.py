from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from crox.admin.schemas import (
    AdminUserResponse,
    AdminUserPageResponse,
    RoleCatalogResponse,
    RolePermissionsUpdateRequest,
    UserRestrictionUpdateRequest,
)
from crox.audit_logs.repository import AuditLogRepository
from crox.authz.context import ActorContext
from crox.authz.dependencies import require_admin
from crox.authz.policy import (
    LOCKED_ROLE_PERMISSIONS,
    known_permission_ids,
    parse_permission_id,
    serialize_permissions,
)
from crox.authz.repository import RolePermissionRepository
from crox.core.database import get_db
from crox.users.models import PlatformRole, User
from crox.users.repository import UserRepository
from crox.users.schemas import PlatformRoleUpdateRequest
from crox.users.service import UserService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ping")
def admin_ping(_: ActorContext = Depends(require_admin)) -> dict[str, str]:
    return {"status": "admin-ok"}


@router.get("/users", response_model=AdminUserPageResponse)
def list_users(
    _: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
    search: str | None = Query(default=None, max_length=100),
    platform_role: PlatformRole | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AdminUserPageResponse:
    users, total = UserRepository(db).list_page(
        limit=limit,
        offset=offset,
        search=search,
        platform_role=platform_role,
    )
    return AdminUserPageResponse(
        items=[AdminUserResponse.model_validate(user) for user in users],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/roles", response_model=list[RoleCatalogResponse])
def list_role_catalog(
    _: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[RoleCatalogResponse]:
    role_permissions = RolePermissionRepository(db).list_all()
    return [
        RoleCatalogResponse(
            role=role,
            permissions=serialize_permissions(role_permissions[role]),
        )
        for role in PlatformRole
    ]


@router.put("/roles/{role}/permissions", response_model=RoleCatalogResponse)
def update_role_permissions(
    role: PlatformRole,
    payload: RolePermissionsUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> RoleCatalogResponse:
    known_permissions = known_permission_ids()
    unknown_permissions = sorted(
        permission
        for permission in set(payload.permissions)
        if permission not in known_permissions
    )
    if unknown_permissions:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown permissions: {', '.join(unknown_permissions)}",
        )

    try:
        next_permissions = {
            parse_permission_id(permission) for permission in payload.permissions
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    locked_permissions = LOCKED_ROLE_PERMISSIONS.get(role, frozenset())
    if not locked_permissions.issubset(next_permissions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin role must keep role management permission.",
        )

    repository = RolePermissionRepository(db)
    previous_permissions = repository.list_by_role(role)
    updated_permissions = repository.replace_role_permissions(role, next_permissions)
    AuditLogRepository(db).record(
        event_type="role.permissions_changed",
        actor_user_id=actor.user_id,
        target_user_id=None,
        metadata_json={
            "platform_role": role.value,
            "old_permissions": serialize_permissions(previous_permissions),
            "new_permissions": serialize_permissions(updated_permissions),
        },
    )
    return RoleCatalogResponse(
        role=role,
        permissions=serialize_permissions(updated_permissions),
    )


@router.patch("/users/{user_id}/platform-role", response_model=AdminUserResponse)
def update_user_platform_role(
    user_id: str,
    payload: PlatformRoleUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    if user_id == actor.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot change their own platform role.",
        )

    repository = UserRepository(db)
    target_user = repository.get_by_id(user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    old_role = target_user.platform_role
    updated_user = repository.update_platform_role(target_user, payload.platform_role)
    AuditLogRepository(db).record(
        event_type="user.platform_role_changed",
        actor_user_id=actor.user_id,
        target_user_id=updated_user.id,
        metadata_json={
            "old_platform_role": str(old_role),
            "new_platform_role": str(updated_user.platform_role),
        },
    )
    return updated_user


@router.patch("/users/{user_id}/restriction", response_model=AdminUserResponse)
def update_user_restriction(
    user_id: str,
    payload: UserRestrictionUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> User:
    return UserService(db).update_account_restriction(
        target_user_id=user_id,
        actor=actor,
        account_status=payload.account_status,
        reason=payload.reason,
        suspended_until=payload.suspended_until,
        internal_note=payload.internal_note,
    )
