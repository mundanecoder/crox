from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from crox.auth.dependencies import get_current_user
from crox.authz.repository import RolePermissionRepository
from crox.authz.policy import serialize_permissions
from crox.core.database import get_db
from crox.users.models import PlatformRole, User
from crox.users.schemas import (
    CurrentUserResponse,
    OnboardingUpdateRequest,
    PublicUserProfileResponse,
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


def current_user_response(user: User, db: Session) -> CurrentUserResponse:
    response = CurrentUserResponse.model_validate(user)
    response.permissions = serialize_permissions(
        RolePermissionRepository(db).list_by_role(PlatformRole(user.platform_role))
    )
    return response
