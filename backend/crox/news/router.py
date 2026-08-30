from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.authz.dependencies import require_permission
from crox.authz.features import AuthzAction, AuthzFeature
from crox.core.database import get_db
from crox.news.schemas import (
    NewsFeedResponse,
    NewsIngestRequest,
    NewsIngestResponse,
    NewsScope,
)
from crox.news.service import NewsFetchError, NewsService

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=NewsFeedResponse)
def list_news(
    request: Request,
    scope: NewsScope = NewsScope.INDIA,
    query: str | None = Query(default=None, max_length=120),
    state: str | None = Query(default=None, max_length=80),
    district: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
) -> NewsFeedResponse:
    items = NewsService(
        db,
        settings=request.app.state.settings,
    ).list_stored(
        scope=scope,
        query=query,
        state=state,
        district=district,
        limit=limit,
    )

    return NewsFeedResponse(
        scope=scope,
        query=query.strip() if query else "",
        state=state.strip() if state else None,
        district=district.strip() if district else None,
        items=items,
    )


@router.post("/ingest", response_model=NewsIngestResponse)
def ingest_news(
    payload: NewsIngestRequest,
    request: Request,
    _actor: ActorContext = Depends(
        require_permission(AuthzFeature.MODERATION, AuthzAction.REVIEW_ISSUE_REQUEST)
    ),
    db: Session = Depends(get_db),
) -> NewsIngestResponse:
    try:
        items, fetched_count, ingested_count = NewsService(
            db,
            settings=request.app.state.settings,
        ).ingest_latest(
            scope=payload.scope,
            query=payload.query,
            state=payload.state,
            district=payload.district,
            limit=payload.limit,
        )
    except NewsFetchError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error

    return NewsIngestResponse(
        scope=payload.scope,
        query=payload.query.strip() if payload.query else "",
        state=payload.state.strip() if payload.state else None,
        district=payload.district.strip() if payload.district else None,
        items=items,
        fetched_count=fetched_count,
        ingested_count=ingested_count,
    )
