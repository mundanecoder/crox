from fastapi import HTTPException, status


class AuthorizationError(HTTPException):
    """Base class for Crox authorization failures."""


class PermissionDeniedError(AuthorizationError):
    def __init__(self, feature: str, action: str) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Permission denied for {feature}:{action}.",
        )
