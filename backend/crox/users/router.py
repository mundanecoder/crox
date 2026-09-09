from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from crox.auth.dependencies import get_current_user, get_unrestricted_current_user
from crox.capabilities.repository import CapabilityRepository
from crox.authz.repository import RolePermissionRepository
from crox.authz.policy import serialize_permissions
from crox.core.database import get_db
from crox.moderators.repository import ModeratorRepository
from crox.users.models import PlatformRole, User
from crox.users.repository import UserRepository
from crox.users.schemas import (
    CurrentUserResponse,
    OnboardingUpdateRequest,
    ProfileContactRequestCreate,
    ProfileContactRequestPageResponse,
    ProfileContactRequestResponse,
    ProfileRelationshipResponse,
    PublicUserProfileResponse,
    UserSettingsUpdateRequest,
)
from crox.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/profiles/{handle}", response_model=PublicUserProfileResponse)
def get_public_profile(
    handle: str,
    db: Session = Depends(get_db),
) -> PublicUserProfileResponse:
    return UserService(db).get_public_profile(handle)


@router.get("/me", response_model=CurrentUserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurrentUserResponse:
    return current_user_response(current_user, db)


@router.put("/me/onboarding", response_model=CurrentUserResponse)
def complete_onboarding(
    payload: OnboardingUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurrentUserResponse:
    user = UserService(db).complete_onboarding(current_user, payload)
    return current_user_response(user, db)


@router.put("/me/settings", response_model=CurrentUserResponse)
def update_settings(
    payload: UserSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurrentUserResponse:
    user = UserService(db).update_settings(current_user, payload)
    return current_user_response(user, db)


@router.put(
    "/me/article-19-comment-acknowledgement",
    response_model=CurrentUserResponse,
)
def acknowledge_article_19_comment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurrentUserResponse:
    user = UserService(db).acknowledge_article_19_comment_rules(current_user)
    return current_user_response(user, db)


@router.get(
    "/profiles/{handle}/relationship",
    response_model=ProfileRelationshipResponse,
)
def get_profile_relationship(
    handle: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileRelationshipResponse:
    return UserService(db).get_profile_relationship(viewer=current_user, handle=handle)


@router.post(
    "/profiles/{handle}/follow",
    response_model=ProfileRelationshipResponse,
)
def follow_profile(
    handle: str,
    current_user: User = Depends(get_unrestricted_current_user),
    db: Session = Depends(get_db),
) -> ProfileRelationshipResponse:
    return UserService(db).follow_profile(follower=current_user, handle=handle)


@router.delete(
    "/profiles/{handle}/follow",
    response_model=ProfileRelationshipResponse,
)
def unfollow_profile(
    handle: str,
    current_user: User = Depends(get_unrestricted_current_user),
    db: Session = Depends(get_db),
) -> ProfileRelationshipResponse:
    return UserService(db).unfollow_profile(follower=current_user, handle=handle)


@router.post(
    "/profiles/{handle}/contact-requests",
    response_model=ProfileContactRequestResponse,
    status_code=201,
)
def create_profile_contact_request(
    handle: str,
    payload: ProfileContactRequestCreate,
    current_user: User = Depends(get_unrestricted_current_user),
    db: Session = Depends(get_db),
) -> ProfileContactRequestResponse:
    return UserService(db).create_contact_request(
        requester=current_user, handle=handle, payload=payload
    )


@router.get(
    "/me/contact-requests",
    response_model=ProfileContactRequestPageResponse,
)
def list_my_profile_contact_requests(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileContactRequestPageResponse:
    return UserService(db).list_my_contact_requests(
        recipient=current_user,
        limit=max(1, min(limit, 100)),
        offset=max(0, offset),
    )


def current_user_response(user: User, db: Session) -> CurrentUserResponse:
    response = CurrentUserResponse.model_validate(user)
    repository = UserRepository(db)
    response.permissions = serialize_permissions(
        RolePermissionRepository(db).list_by_role(PlatformRole(user.platform_role))
    )
    capability_repository = CapabilityRepository(db)
    response.active_capabilities = (
        capability_repository.list_active_capability_values_for_users([user.id]).get(
            user.id,
            [],
        )
    )
    response.active_capability_grants = (
        capability_repository.list_active_grants_for_users([user.id]).get(user.id, [])
    )
    response.moderator_assignments = ModeratorRepository(
        db
    ).list_active_assignments_for_user(user.id)
    response.follower_count = repository.count_followers(user)
    response.following_count = repository.count_following(user)
    return response
