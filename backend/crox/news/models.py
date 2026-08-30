from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from crox.core.database import Base


class NewsClassificationStatus(StrEnum):
    AZURE_OPENAI = "azure_openai"
    FALLBACK = "fallback"
    FAILED = "failed"


class NewsArticle(Base):
    __tablename__ = "news_articles"

    id: Mapped[str] = mapped_column(
        String, primary_key=True, default=lambda: str(uuid4())
    )
    url_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str] = mapped_column(String(1200))
    source_name: Mapped[str] = mapped_column(String(180))
    source_url: Mapped[str | None] = mapped_column(String(1200), nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(1200), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    summary: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(40), index=True)
    query: Mapped[str] = mapped_column(String(180), default="", index=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    district: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(80), default="general", index=True)
    geography_level: Mapped[str] = mapped_column(String(40), default="unknown")
    detected_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    detected_district: Mapped[str | None] = mapped_column(String(80), nullable=True)
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    civic_relevance: Mapped[int] = mapped_column(Integer, default=0, index=True)
    classification_summary: Mapped[str] = mapped_column(Text, default="")
    detailed_summary: Mapped[str] = mapped_column(Text, default="")
    classification_status: Mapped[NewsClassificationStatus] = mapped_column(
        String(40), default=NewsClassificationStatus.FALLBACK.value, index=True
    )
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
