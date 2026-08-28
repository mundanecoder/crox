from dataclasses import dataclass
from typing import Protocol

import httpx
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response
from starlette.status import HTTP_401_UNAUTHORIZED

from crox.core.config import Settings


PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/favicon.ico",
    "/api/v1/webhooks/clerk",
}


@dataclass(frozen=True)
class ClerkIdentity:
    clerk_user_id: str
    email: str | None = None
    display_name: str | None = None


class ClerkTokenVerifier(Protocol):
    def verify(self, request: Request) -> ClerkIdentity:
        """Return a Clerk identity for a protected FastAPI request."""


class SDKClerkTokenVerifier:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def verify(self, request: Request) -> ClerkIdentity:
        if not self._settings.clerk_secret_key:
            raise RuntimeError("CLERK_SECRET_KEY is required for Clerk authentication.")

        try:
            from clerk_backend_api import Clerk, AuthenticateRequestOptions, sdk
            from clerk_backend_api.security.types import AuthStatus
        except ImportError as exc:
            raise RuntimeError(
                "clerk-backend-api is required. Install the backend dependencies first."
            ) from exc

        options_kwargs: dict[str, object] = {"secret_key": self._settings.clerk_secret_key}
        if self._settings.clerk_authorized_parties:
            options_kwargs["authorized_parties"] = self._settings.clerk_authorized_parties

        httpx_request = httpx.Request(
            method=request.method,
            url=str(request.url),
            headers=dict(request.headers),
        )
        auth_state = sdk.authenticate_request(
            httpx_request, AuthenticateRequestOptions(**options_kwargs)
        )
        if auth_state.status != AuthStatus.SIGNED_IN:
            reason = getattr(auth_state, "reason", None)
            raise ValueError(f"Clerk authentication failed: {reason}")

        payload = getattr(auth_state, "payload", None) or {}
        clerk_user_id = payload.get("sub")
        if not clerk_user_id:
            raise ValueError("Clerk token did not include a subject.")

        email = payload.get("email") or payload.get("email_address")
        display_name = payload.get("name")

        if not email:
            clerk = Clerk(bearer_auth=self._settings.clerk_secret_key)
            clerk_user = clerk.users.get(user_id=clerk_user_id)
            email_addresses = getattr(clerk_user, "email_addresses", []) or []
            email = (
                getattr(email_addresses[0], "email_address", None)
                if email_addresses
                else None
            )
            first_name = getattr(clerk_user, "first_name", None)
            last_name = getattr(clerk_user, "last_name", None)
            display_name = " ".join(
                part for part in [first_name, last_name] if part
            ) or display_name

        return ClerkIdentity(
            clerk_user_id=str(clerk_user_id),
            email=str(email) if email else None,
            display_name=str(display_name) if display_name else None,
        )


class ClerkAuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        *,
        settings: Settings,
        verifier: ClerkTokenVerifier,
    ) -> None:
        super().__init__(app)
        self._settings = settings
        self._verifier = verifier

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method == "OPTIONS" or self._is_public_path(request.url.path):
            return await call_next(request)

        auth_header = request.headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=HTTP_401_UNAUTHORIZED,
                content={"detail": "Missing bearer token."},
                headers={"WWW-Authenticate": "Bearer"},
            )

        try:
            request.state.clerk_identity = self._verifier.verify(request)
        except Exception:
            return JSONResponse(
                status_code=HTTP_401_UNAUTHORIZED,
                content={"detail": "Authentication failed."},
                headers={"WWW-Authenticate": "Bearer"},
            )

        return await call_next(request)

    @staticmethod
    def _is_public_path(path: str) -> bool:
        return path in PUBLIC_PATHS or path.startswith("/docs/") or path.startswith(
            "/static/"
        )
