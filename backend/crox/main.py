from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from crox.admin.router import router as admin_router
from crox.auth.clerk import ClerkAuthMiddleware, ClerkTokenVerifier, SDKClerkTokenVerifier
from crox.bootstrap import seed_database
from crox.core.config import Settings, get_settings
from crox.core.database import create_engine_and_sessionmaker
from crox.core.rate_limit import RateLimiter, create_rate_limiter
from crox.email import EmailSender, create_email_sender
from crox.issue_requests.router import router as issue_requests_router
from crox.issues.router import router as issues_router
from crox.media.router import router as media_router
from crox.moderation.router import router as moderation_router
from crox.moderators.router import router as moderator_invitations_router
from crox.news.router import router as news_router
from crox.notifications.router import router as notifications_router
from crox.participation.router import router as participation_router
from crox.storage import StorageSigner, create_storage_signer
from crox.users.router import router as users_router
from crox.video_updates.router import router as video_updates_router
from crox.webhooks.router import router as webhooks_router


def create_app(
    *,
    settings: Settings | None = None,
    clerk_verifier: ClerkTokenVerifier | None = None,
    storage_signer: StorageSigner | None = None,
    rate_limiter: RateLimiter | None = None,
    email_sender: EmailSender | None = None,
) -> FastAPI:
    app_settings = settings or get_settings()
    engine, session_factory = create_engine_and_sessionmaker(app_settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        seed_database(app.state.db_session_factory)
        yield

    app = FastAPI(title="Crox API", version="0.1.0", lifespan=lifespan)
    app.state.settings = app_settings
    app.state.db_engine = engine
    app.state.db_session_factory = session_factory
    app.state.storage_signer = storage_signer or create_storage_signer(app_settings)
    app.state.rate_limiter = rate_limiter or create_rate_limiter(app_settings)
    app.state.email_sender = email_sender or create_email_sender(app_settings)

    app.add_middleware(
        ClerkAuthMiddleware,
        settings=app_settings,
        verifier=clerk_verifier or SDKClerkTokenVerifier(app_settings),
    )

    if app_settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=app_settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=[
                "Crox-Credits-Mode",
                "Crox-Credits-Charged-Units",
                "Crox-Credits-Remaining-Units",
                "Crox-Credits-Correlation-Id",
                "Crox-Credits-Ledger-Entry-Id",
                "Idempotency-Replayed",
            ],
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(users_router, prefix="/api/v1")
    app.include_router(issues_router, prefix="/api/v1")
    app.include_router(media_router, prefix="/api/v1")
    app.include_router(issue_requests_router, prefix="/api/v1")
    app.include_router(moderation_router, prefix="/api/v1")
    app.include_router(moderator_invitations_router, prefix="/api/v1")
    app.include_router(news_router, prefix="/api/v1")
    app.include_router(notifications_router, prefix="/api/v1")
    app.include_router(video_updates_router, prefix="/api/v1")
    app.include_router(participation_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(webhooks_router, prefix="/api/v1")

    return app


app = create_app()
