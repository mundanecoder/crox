from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from crox.news.models import NewsArticle
from crox.news.schemas import NewsScope


class NewsRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_articles(
        self,
        *,
        scope: NewsScope,
        query: str | None,
        state: str | None,
        district: str | None,
        limit: int,
    ) -> list[NewsArticle]:
        statement = select(NewsArticle)
        filters = []

        if scope == NewsScope.WORLD:
            filters.append(NewsArticle.scope == NewsScope.WORLD.value)
        elif scope == NewsScope.INDIA:
            filters.append(
                NewsArticle.scope.in_(
                    [
                        NewsScope.INDIA.value,
                        NewsScope.STATE.value,
                        NewsScope.DISTRICT.value,
                    ]
                )
            )
        elif scope == NewsScope.STATE and state:
            filters.append(
                or_(
                    NewsArticle.state == state,
                    NewsArticle.detected_state == state,
                )
            )
        elif scope == NewsScope.DISTRICT and state and district:
            filters.append(
                or_(
                    NewsArticle.state == state,
                    NewsArticle.detected_state == state,
                )
            )
            filters.append(
                or_(
                    NewsArticle.district == district,
                    NewsArticle.detected_district == district,
                )
            )

        normalized_query = query.strip().lower() if query else ""
        if normalized_query:
            pattern = f"%{normalized_query}%"
            filters.append(
                func.lower(
                    NewsArticle.title
                    + " "
                    + NewsArticle.summary
                    + " "
                    + NewsArticle.detailed_summary
                    + " "
                    + NewsArticle.category
                    + " "
                    + NewsArticle.query
                ).like(pattern)
            )

        if filters:
            statement = statement.where(*filters)

        return list(
            self._db.scalars(
                statement.order_by(
                    desc(NewsArticle.published_at),
                    desc(NewsArticle.created_at),
                ).limit(limit)
            )
        )

    def upsert_articles(self, articles: list[NewsArticle]) -> int:
        ingested_count = 0
        for article in articles:
            existing = self._db.scalar(
                select(NewsArticle).where(NewsArticle.url_hash == article.url_hash)
            )
            if existing is None:
                self._db.add(article)
                ingested_count += 1
                continue

            existing.title = article.title
            existing.url = article.url
            existing.source_name = article.source_name
            existing.source_url = article.source_url
            existing.image_url = article.image_url
            existing.published_at = article.published_at
            existing.summary = article.summary
            existing.scope = article.scope
            existing.query = article.query
            existing.state = article.state
            existing.district = article.district
            existing.category = article.category
            existing.geography_level = article.geography_level
            existing.detected_state = article.detected_state
            existing.detected_district = article.detected_district
            existing.topics = article.topics
            existing.civic_relevance = article.civic_relevance
            existing.classification_summary = article.classification_summary
            existing.detailed_summary = article.detailed_summary
            existing.classification_status = article.classification_status
            existing.raw_payload = article.raw_payload
            self._db.add(existing)

        self._db.flush()
        return ingested_count

    def list_google_news_redirects(self, *, limit: int) -> list[NewsArticle]:
        return list(
            self._db.scalars(
                select(NewsArticle)
                .where(NewsArticle.url.like("https://news.google.com/%"))
                .order_by(desc(NewsArticle.created_at))
                .limit(limit)
            )
        )

    def save(self, article: NewsArticle) -> NewsArticle:
        self._db.add(article)
        self._db.flush()
        self._db.refresh(article)
        return article
