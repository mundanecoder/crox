from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from crox.admin.schemas import (
    AdminPlatformRoleUpdateRequest,
    AdminUserResponse,
    AdminUserPageResponse,
    RoleCatalogResponse,
    UserClipUploadAccessUpdateRequest,
    RolePermissionsUpdateRequest,
    UserRestrictionHistoryItemResponse,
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
from crox.capabilities.models import UserCapability
from crox.capabilities.repository import CapabilityRepository
from crox.core.database import get_db
from crox.issues.models import Issue, IssueStatus
from crox.moderators.schemas import (
    ModeratorInvitationCreate,
    ModeratorInvitationResponse,
    ModeratorInvitationReview,
)
from crox.moderators.repository import ModeratorRepository
from crox.moderators.service import ModeratorService
from crox.notifications.service import NotificationService
from crox.users.models import AccountStatus, PlatformRole, User
from crox.users.repository import UserRepository
from crox.users.service import UserService

router = APIRouter(prefix="/admin", tags=["admin"])

RESTRICTION_AUDIT_EVENTS = {"user.suspended", "user.banned", "user.restored"}


@router.get("/ping")
def admin_ping(_: ActorContext = Depends(require_admin)) -> dict[str, str]:
    return {"status": "admin-ok"}


@router.get("/users", response_model=AdminUserPageResponse)
def list_users(
    _: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
    search: str | None = Query(default=None, max_length=100),
    platform_role: PlatformRole | None = None,
    account_status: AccountStatus | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> AdminUserPageResponse:
    users, total = UserRepository(db).list_page(
        limit=limit,
        offset=offset,
        search=search,
        platform_role=platform_role,
        account_status=account_status,
    )
    capability_repository = CapabilityRepository(db)
    user_ids = [user.id for user in users]
    active_capabilities = capability_repository.list_active_capability_values_for_users(
        user_ids
    )
    active_grants = capability_repository.list_active_grants_for_users(user_ids)
    moderator_repository = ModeratorRepository(db)
    moderator_assignments = {
        user.id: moderator_repository.list_active_assignments_for_user(user.id)
        for user in users
    }
    return AdminUserPageResponse(
        items=[
            _admin_user_response(
                user,
                active_capabilities=active_capabilities,
                active_grants=active_grants,
                moderator_assignments=moderator_assignments,
            )
            for user in users
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/users/{user_id}/restriction-history",
    response_model=list[UserRestrictionHistoryItemResponse],
)
def list_user_restriction_history(
    user_id: str,
    _: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[UserRestrictionHistoryItemResponse]:
    repository = UserRepository(db)
    target_user = repository.get_by_id(user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    events = AuditLogRepository(db).list_target_events(
        target_user_id=user_id,
        event_types=RESTRICTION_AUDIT_EVENTS,
        limit=limit,
    )
    actor_ids = {event.actor_user_id for event in events}
    actors = {actor_id: repository.get_by_id(actor_id) for actor_id in actor_ids}
    return [
        UserRestrictionHistoryItemResponse(
            id=event.id,
            event_type=event.event_type,
            actor_user_id=event.actor_user_id,
            actor_display_name=actors[event.actor_user_id].display_name
            if actors.get(event.actor_user_id) is not None
            else None,
            actor_email=actors[event.actor_user_id].email
            if actors.get(event.actor_user_id) is not None
            else None,
            target_user_id=event.target_user_id,
            old_account_status=event.metadata_json.get("old_account_status"),
            new_account_status=event.metadata_json.get("new_account_status"),
            old_suspended_until=event.metadata_json.get("old_suspended_until"),
            suspended_until=event.metadata_json.get("suspended_until"),
            reason=event.metadata_json.get("reason"),
            internal_note=event.metadata_json.get("internal_note"),
            created_at=event.created_at,
        )
        for event in events
    ]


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


@router.get(
    "/moderator-invitations",
    response_model=list[ModeratorInvitationResponse],
)
def list_moderator_invitations(
    _: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[ModeratorInvitationResponse]:
    return [
        ModeratorInvitationResponse.model_validate(invitation)
        for invitation in ModeratorService(db).list_invitations()
    ]


@router.post(
    "/moderator-invitations",
    response_model=ModeratorInvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_moderator_invitation(
    payload: ModeratorInvitationCreate,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return ModeratorService(db).create_invitation(actor=actor, payload=payload)


@router.patch(
    "/moderator-invitations/{invitation_id}/review",
    response_model=ModeratorInvitationResponse,
)
def review_moderator_invitation(
    invitation_id: str,
    payload: ModeratorInvitationReview,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return ModeratorService(db).review_invitation(
        invitation_id=invitation_id,
        actor=actor,
        payload=payload,
    )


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
            detail="Administrative roles must keep role management permission.",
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
    payload: AdminPlatformRoleUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserResponse:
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
    moderator_repository = ModeratorRepository(db)
    created_assignment = None
    removed_assignments = []
    if _is_scoped_moderator_role(payload.platform_role) and payload.state:
        removed_assignments = moderator_repository.remove_active_assignments_for_user(
            updated_user.id
        )
        allowed_actions = [
            action.value for action in payload.allowed_actions
        ] or ["create_issue_requests"]
        created_assignment = moderator_repository.create_direct_assignment(
            user_id=updated_user.id,
            assigned_by_admin_id=actor.user_id,
            state=payload.state,
            district=payload.district,
            topics=payload.topics,
            allowed_actions=allowed_actions,
            expires_at=payload.expires_at,
        )
        NotificationService(db).notify_moderator_access_assigned(
            user=updated_user,
            role=payload.platform_role.value,
            state=created_assignment.state,
            district=created_assignment.district,
            topics=created_assignment.topics or [],
            allowed_actions=created_assignment.allowed_actions or [],
        )
    elif not _is_scoped_moderator_role(payload.platform_role):
        removed_assignments = moderator_repository.remove_active_assignments_for_user(
            updated_user.id
        )
    AuditLogRepository(db).record(
        event_type="user.platform_role_changed",
        actor_user_id=actor.user_id,
        target_user_id=updated_user.id,
        metadata_json={
            "old_platform_role": str(old_role),
            "new_platform_role": str(updated_user.platform_role),
            "moderator_assignment_id": created_assignment.id
            if created_assignment is not None
            else None,
            "removed_moderator_assignment_ids": [
                assignment.id for assignment in removed_assignments
            ],
            "reason": payload.reason,
        },
    )
    return _admin_user_response_for_user(db, updated_user)


def _is_scoped_moderator_role(role: PlatformRole) -> bool:
    return role in {PlatformRole.MODERATOR, PlatformRole.SUPER_MODERATOR}


@router.patch("/users/{user_id}/restriction", response_model=AdminUserResponse)
def update_user_restriction(
    user_id: str,
    payload: UserRestrictionUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    updated_user = UserService(db).update_account_restriction(
        target_user_id=user_id,
        actor=actor,
        account_status=payload.account_status,
        reason=payload.reason,
        suspended_until=payload.suspended_until,
        internal_note=payload.internal_note,
    )
    return _admin_user_response_for_user(db, updated_user)


@router.patch(
    "/users/{user_id}/clip-upload-access",
    response_model=AdminUserResponse,
)
def update_user_clip_upload_access(
    user_id: str,
    payload: UserClipUploadAccessUpdateRequest,
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    repository = UserRepository(db)
    target_user = repository.get_by_id(user_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if payload.enabled and payload.scope_type.value == "issue":
        issue = db.get(Issue, payload.issue_id)
        if issue is None or issue.status == IssueStatus.ARCHIVED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Issue room not found.",
            )

    capability_repository = CapabilityRepository(db)
    if payload.enabled:
        grant = capability_repository.set_grant(
            user_id=target_user.id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
            enabled=True,
            admin_user_id=actor.user_id,
            reason=payload.reason,
            expires_at=payload.expires_at,
            scope_type=payload.scope_type,
            state=payload.state,
            district=payload.district,
            issue_id=payload.issue_id,
        )
        grant_ids = [grant.id] if grant is not None else []
    else:
        revoked_grants = capability_repository.revoke_active_grants(
            user_id=target_user.id,
            capability=UserCapability.ISSUE_VIDEO_CREATE,
            admin_user_id=actor.user_id,
            reason=payload.reason,
        )
        grant = None
        grant_ids = [revoked_grant.id for revoked_grant in revoked_grants]
    AuditLogRepository(db).record(
        event_type="user.capability_changed",
        actor_user_id=actor.user_id,
        target_user_id=target_user.id,
        metadata_json={
            "capability": UserCapability.ISSUE_VIDEO_CREATE.value,
            "enabled": payload.enabled,
            "scope_type": payload.scope_type.value,
            "state": payload.state,
            "district": payload.district,
            "issue_id": payload.issue_id,
            "grant_id": grant.id if grant is not None else None,
            "grant_ids": grant_ids,
            "reason": payload.reason,
            "expires_at": payload.expires_at.isoformat()
            if payload.expires_at is not None
            else None,
        },
    )
    return _admin_user_response_for_user(db, target_user)


def _admin_user_response_for_user(db: Session, user: User) -> AdminUserResponse:
    capability_repository = CapabilityRepository(db)
    active_capabilities = capability_repository.list_active_capability_values_for_users(
        [user.id]
    )
    active_grants = capability_repository.list_active_grants_for_users([user.id])
    moderator_assignments = {
        user.id: ModeratorRepository(db).list_active_assignments_for_user(user.id)
    }
    return _admin_user_response(
        user,
        active_capabilities=active_capabilities,
        active_grants=active_grants,
        moderator_assignments=moderator_assignments,
    )


def _admin_user_response(
    user: User,
    *,
    active_capabilities: dict[str, list[str]],
    active_grants: dict[str, list],
    moderator_assignments: dict[str, list],
) -> AdminUserResponse:
    return AdminUserResponse.model_validate(
        {
            **user.__dict__,
            "active_capabilities": active_capabilities.get(user.id, []),
            "active_capability_grants": active_grants.get(user.id, []),
            "moderator_assignments": moderator_assignments.get(user.id, []),
        }
    )
