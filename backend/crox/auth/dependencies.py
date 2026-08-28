from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from crox.auth.clerk import ClerkIdentity
from crox.core.database import get_db
from crox.users.models import User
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
