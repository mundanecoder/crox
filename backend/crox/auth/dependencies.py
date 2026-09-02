from datetime import UTC, datetime

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from crox.auth.clerk import ClerkIdentity
from crox.core.database import get_db
from crox.users.models import AccountStatus, User
from crox.users.service import UserService


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    identity = getattr(request.state, "clerk_identity", None)
    if not isinstance(identity, ClerkIdentity):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )
    return UserService(db, settings=request.app.state.settings).resolve_clerk_user(
        identity
    )


def get_unrestricted_current_user(
    current_user: User = Depends(get_current_user),
) -> User:
    account_status = AccountStatus(current_user.account_status)
    if account_status == AccountStatus.ACTIVE:
        return current_user
    if account_status == AccountStatus.SUSPENDED:
        suspended_until = current_user.suspended_until
        if suspended_until is not None and suspended_until.tzinfo is None:
            suspended_until = suspended_until.replace(tzinfo=UTC)
        if suspended_until is not None and suspended_until <= datetime.now(UTC):
            return current_user
        until = suspended_until.isoformat() if suspended_until is not None else "later"
        reason = current_user.restriction_reason or "Contact support for details."
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your account is suspended until {until}. Reason: {reason}",
        )
    reason = current_user.restriction_reason or "Contact support for details."
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Your account is banned from posting. Reason: {reason}",
    )
