from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class NewsScope(StrEnum):
    WORLD = "world"
    INDIA = "india"
    STATE = "state"
    DISTRICT = "district"


class NewsItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    url: str
    source_name: str
    source_url: str | None = None
    image_url: str | None = None
    published_at: datetime | None = None
    summary: str = ""
    category: str = "general"
    geography_level: str = "unknown"
    detected_state: str | None = None
    detected_district: str | None = None
    topics: list[str] = Field(default_factory=list)
    civic_relevance: int = 0
    classification_summary: str = ""
    detailed_summary: str = ""
    classification_status: str = "fallback"
    stored_at: datetime | None = None


class NewsFeedResponse(BaseModel):
    scope: NewsScope
    query: str
    state: str | None = None
    district: str | None = None
    items: list[NewsItem] = Field(default_factory=list)


class NewsIngestRequest(BaseModel):
    scope: NewsScope = NewsScope.INDIA
    query: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    limit: int = Field(default=12, ge=1, le=30)


class NewsIngestResponse(NewsFeedResponse):
    fetched_count: int
    ingested_count: int
