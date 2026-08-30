from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
import json
import re
from urllib.parse import urlparse
from urllib.parse import quote_plus
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import httpx
from sqlalchemy.orm import Session

from crox.core.config import Settings
from crox.news.models import NewsArticle, NewsClassificationStatus
from crox.news.repository import NewsRepository
from crox.news.schemas import NewsItem, NewsScope


class NewsFetchError(RuntimeError):
    pass


@dataclass(frozen=True)
class FetchedNewsItem:
    title: str
    url: str
    source_name: str
    source_url: str | None
    image_url: str | None
    published_at: datetime | None
    summary: str


@dataclass(frozen=True)
class NewsClassification:
    category: str
    geography_level: str
    detected_state: str | None
    detected_district: str | None
    topics: list[str]
    civic_relevance: int
    classification_summary: str
    detailed_summary: str
    status: NewsClassificationStatus


class NewsService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self._repository = NewsRepository(db)
        self._settings = settings

    def list_stored(
        self,
        *,
        scope: NewsScope,
        query: str | None,
        state: str | None,
        district: str | None,
        limit: int,
    ) -> list[NewsItem]:
        articles = self._repository.list_articles(
            scope=scope,
            query=query,
            state=state.strip() if state else None,
            district=district.strip() if district else None,
            limit=limit,
        )
        return [self._to_schema(article) for article in articles]

    def ingest_latest(
        self,
        *,
        scope: NewsScope,
        query: str | None,
        state: str | None,
        district: str | None,
        limit: int,
    ) -> tuple[list[NewsItem], int, int]:
        normalized_query = query.strip() if query else ""
        normalized_state = state.strip() if state else None
        normalized_district = district.strip() if district else None
        search_query = self._build_query(
            scope=scope,
            query=normalized_query,
            state=normalized_state,
            district=normalized_district,
        )
        feed_url = self._google_news_rss_url(search_query, scope=scope)
        xml_bytes = self._fetch(feed_url)
        fetched_items = self._parse_rss(xml_bytes)[:limit]
        classifier = AzureOpenAINewsClassifier(self._settings)
        classifications = classifier.classify_many(
            fetched_items,
            requested_scope=scope,
            requested_state=normalized_state,
            requested_district=normalized_district,
        )

        articles = [
            self._to_article(
                item,
                classification=classification,
                scope=scope,
                query=normalized_query,
                state=normalized_state,
                district=normalized_district,
            )
            for item, classification in zip(fetched_items, classifications, strict=True)
        ]
        ingested_count = self._repository.upsert_articles(articles)
        items = self.list_stored(
            scope=scope,
            query=normalized_query,
            state=normalized_state,
            district=normalized_district,
            limit=limit,
        )
        return items, len(fetched_items), ingested_count

    def _to_article(
        self,
        item: FetchedNewsItem,
        *,
        classification: NewsClassification,
        scope: NewsScope,
        query: str,
        state: str | None,
        district: str | None,
    ) -> NewsArticle:
        return NewsArticle(
            url_hash=sha256(item.url.encode()).hexdigest(),
            title=item.title[:500],
            url=item.url[:1200],
            source_name=item.source_name[:180],
            source_url=item.source_url[:1200] if item.source_url else None,
            image_url=item.image_url[:1200] if item.image_url else None,
            published_at=item.published_at,
            summary=item.summary,
            scope=scope.value,
            query=query,
            state=state,
            district=district,
            category=classification.category,
            geography_level=classification.geography_level,
            detected_state=classification.detected_state,
            detected_district=classification.detected_district,
            topics=classification.topics,
            civic_relevance=classification.civic_relevance,
            classification_summary=classification.classification_summary,
            detailed_summary=classification.detailed_summary,
            classification_status=classification.status.value,
            raw_payload={
                "title": item.title,
                "url": item.url,
                "source_name": item.source_name,
                "source_url": item.source_url,
                "image_url": item.image_url,
                "published_at": item.published_at.isoformat()
                if item.published_at
                else None,
                "summary": item.summary,
            },
        )

    def _to_schema(self, article: NewsArticle) -> NewsItem:
        return NewsItem(
            id=article.id,
            title=article.title,
            url=article.url,
            source_name=article.source_name,
            source_url=article.source_url,
            image_url=article.image_url,
            published_at=article.published_at,
            summary=article.summary,
            category=article.category,
            geography_level=article.geography_level,
            detected_state=article.detected_state,
            detected_district=article.detected_district,
            topics=article.topics or [],
            civic_relevance=article.civic_relevance,
            classification_summary=article.classification_summary,
            detailed_summary=article.detailed_summary,
            classification_status=str(article.classification_status),
            stored_at=article.created_at,
        )

    def _build_query(
        self,
        *,
        scope: NewsScope,
        query: str | None,
        state: str | None,
        district: str | None,
    ) -> str:
        terms = [query.strip()] if query and query.strip() else []

        if scope == NewsScope.WORLD:
            return " ".join(terms) or "world news"

        terms.append("India")
        if scope in {NewsScope.STATE, NewsScope.DISTRICT} and state and state.strip():
            terms.append(state.strip())
        if scope == NewsScope.DISTRICT and district and district.strip():
            terms.append(district.strip())

        if len(terms) == 1:
            terms.append("latest news")

        return " ".join(terms)

    def _google_news_rss_url(self, query: str, *, scope: NewsScope) -> str:
        if scope == NewsScope.WORLD:
            return (
                "https://news.google.com/rss/search?"
                f"q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"
            )
        return (
            "https://news.google.com/rss/search?"
            f"q={quote_plus(query)}&hl=en-IN&gl=IN&ceid=IN:en"
        )

    def _fetch(self, url: str) -> bytes:
        request = Request(
            url,
            headers={
                "User-Agent": (
                    "CroxNewsMVP/0.1 "
                    "(contact: local-development; RSS preview fetcher)"
                )
            },
        )
        try:
            with urlopen(request, timeout=8) as response:
                return response.read()
        except OSError as error:
            raise NewsFetchError("Latest news could not be loaded.") from error

    def _parse_rss(self, xml_bytes: bytes) -> list[FetchedNewsItem]:
        try:
            root = ElementTree.fromstring(xml_bytes)
        except ElementTree.ParseError as error:
            raise NewsFetchError("Latest news feed could not be parsed.") from error

        items: list[FetchedNewsItem] = []
        for item in root.findall("./channel/item"):
            title = _text(item, "title")
            url = _text(item, "link")
            if not title or not url:
                continue
            resolved_url = _resolve_news_url(url)

            source = item.find("source")
            source_name = (
                unescape(source.text.strip())
                if source is not None and source.text and source.text.strip()
                else "News source"
            )
            source_url = source.attrib.get("url") if source is not None else None
            image_url = _extract_image_url(item)
            published_at = _parse_pub_date(_text(item, "pubDate"))
            summary = _strip_html(unescape(_text(item, "description")))

            items.append(
                FetchedNewsItem(
                    title=unescape(title),
                    url=resolved_url,
                    source_name=source_name,
                    source_url=source_url,
                    image_url=image_url,
                    published_at=published_at,
                    summary=summary,
                )
            )

        return items


class AzureOpenAINewsClassifier:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def classify_many(
        self,
        items: list[FetchedNewsItem],
        *,
        requested_scope: NewsScope,
        requested_state: str | None,
        requested_district: str | None,
    ) -> list[NewsClassification]:
        fallbacks = [
            _fallback_classification(
                item,
                requested_scope=requested_scope,
                requested_state=requested_state,
                requested_district=requested_district,
                status=NewsClassificationStatus.FALLBACK,
            )
            for item in items
        ]
        if not self._is_configured:
            return fallbacks

        try:
            payloads = self._request_classification(
                items,
                requested_scope=requested_scope,
                requested_state=requested_state,
                requested_district=requested_district,
            )
        except (httpx.HTTPError, KeyError, TypeError, ValueError, json.JSONDecodeError):
            return [
                _fallback_classification(
                    item,
                    requested_scope=requested_scope,
                    requested_state=requested_state,
                    requested_district=requested_district,
                    status=NewsClassificationStatus.FAILED,
                )
                for item in items
            ]

        classifications: list[NewsClassification] = []
        for index, fallback in enumerate(fallbacks):
            payload = payloads[index] if index < len(payloads) else {}
            classifications.append(
                _classification_from_payload(
                    payload,
                    fallback=fallback,
                    status=NewsClassificationStatus.AZURE_OPENAI,
                )
            )
        return classifications

    @property
    def _is_configured(self) -> bool:
        return bool(
            self._settings.azure_openai_endpoint
            and self._settings.azure_openai_api_key
            and self._settings.azure_openai_deployment
        )

    def _request_classification(
        self,
        items: list[FetchedNewsItem],
        *,
        requested_scope: NewsScope,
        requested_state: str | None,
        requested_district: str | None,
    ) -> list[dict[str, object]]:
        endpoint = self._settings.azure_openai_endpoint
        deployment = self._settings.azure_openai_deployment
        api_key = self._settings.azure_openai_api_key
        if not endpoint or not deployment or not api_key:
            raise ValueError("Azure OpenAI settings are incomplete.")

        url = (
            f"{endpoint.rstrip('/')}/openai/deployments/{deployment}"
            f"/chat/completions?api-version={self._settings.azure_openai_api_version}"
        )
        response = httpx.post(
            url,
            headers={"api-key": api_key, "Content-Type": "application/json"},
            json={
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Classify public-interest news for Crox. Return only "
                            "strict JSON in this shape: {\"items\":[...]}. Each "
                            "item must include category, geography_level, "
                            "detected_state, detected_district, topics, "
                            "civic_relevance, classification_summary, and "
                            "detailed_summary. Preserve input order."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "requested_scope": requested_scope.value,
                                "requested_state": requested_state,
                                "requested_district": requested_district,
                                "items": [
                                    {
                                        "index": index,
                                        "title": item.title,
                                        "summary": item.summary,
                                        "source_name": item.source_name,
                                        "published_at": item.published_at.isoformat()
                                        if item.published_at
                                        else None,
                                    }
                                    for index, item in enumerate(items)
                                ],
                            }
                        ),
                    },
                ],
            },
            timeout=6,
        )
        response.raise_for_status()
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise ValueError("Azure OpenAI response was not a JSON object.")
        parsed_items = parsed.get("items")
        if not isinstance(parsed_items, list):
            raise ValueError("Azure OpenAI response did not include items.")
        return [item for item in parsed_items if isinstance(item, dict)]


def _classification_from_payload(
    payload: dict[str, object],
    *,
    fallback: NewsClassification,
    status: NewsClassificationStatus,
) -> NewsClassification:
    topics_value = payload.get("topics")
    topics = [
        str(topic).strip().lower()[:60]
        for topic in topics_value
        if str(topic).strip()
    ] if isinstance(topics_value, list) else fallback.topics
    return NewsClassification(
        category=_clean_label(payload.get("category"), fallback.category),
        geography_level=_clean_label(
            payload.get("geography_level"),
            fallback.geography_level,
        ),
        detected_state=_clean_optional(payload.get("detected_state"))
        or fallback.detected_state,
        detected_district=_clean_optional(payload.get("detected_district"))
        or fallback.detected_district,
        topics=topics[:8],
        civic_relevance=_clamp_int(payload.get("civic_relevance"), 0, 100),
        classification_summary=_clean_text(
            payload.get("classification_summary"),
            fallback.classification_summary,
        ),
        detailed_summary=_clean_detail(
            payload.get("detailed_summary"),
            fallback.detailed_summary,
        ),
        status=status,
    )


def _fallback_classification(
    item: FetchedNewsItem,
    *,
    requested_scope: NewsScope,
    requested_state: str | None,
    requested_district: str | None,
    status: NewsClassificationStatus,
) -> NewsClassification:
    combined = f"{item.title} {item.summary}".lower()
    categories = {
        "floods": ["flood", "waterlogging", "rain", "landslide", "erosion"],
        "roads": ["road", "highway", "bridge", "traffic", "pothole", "transport"],
        "education": ["school", "college", "exam", "student", "teacher"],
        "health": ["hospital", "health", "doctor", "clinic", "medicine"],
        "jobs": ["job", "employment", "wage", "worker", "recruitment", "livelihood"],
        "governance": ["government", "court", "scheme", "policy", "service"],
        "grievances": ["grievance", "complaint", "protest", "petition"],
        "sanitation": ["sanitation", "garbage", "waste", "sewage", "drain"],
        "safety": ["crime", "accident", "fire", "safety", "violence"],
        "environment": ["pollution", "forest", "river", "climate", "waste"],
    }
    category = "general"
    for candidate, keywords in categories.items():
        if any(keyword in combined for keyword in keywords):
            category = candidate
            break

    civic_keywords = [
        "public",
        "citizen",
        "government",
        "road",
        "flood",
        "school",
        "hospital",
        "water",
        "traffic",
        "court",
    ]
    civic_relevance = 75 if any(word in combined for word in civic_keywords) else 40
    summary = _summarize(item.summary or item.title)
    detail = _detailed_fallback_summary(item)
    topics = [category]
    if requested_state:
        topics.append(requested_state.lower())
    if requested_district:
        topics.append(requested_district.lower())

    return NewsClassification(
        category=category,
        geography_level=requested_scope.value,
        detected_state=requested_state,
        detected_district=requested_district,
        topics=list(dict.fromkeys(topics)),
        civic_relevance=civic_relevance,
        classification_summary=summary,
        detailed_summary=detail,
        status=status,
    )


def _clean_label(value: object, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    return value.strip().lower().replace(" ", "_")[:80]


def _clean_optional(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()[:80]


def _clean_text(value: object, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    return _summarize(value)


def _clean_detail(value: object, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    text = value.replace("\n", " ").strip()
    return text[:1400]


def _clamp_int(value: object, lower: int, upper: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return lower
    return max(lower, min(upper, number))


def _summarize(value: str) -> str:
    text = value.replace("\n", " ").strip()
    return text[:237] + "..." if len(text) > 240 else text


def _detailed_fallback_summary(item: FetchedNewsItem) -> str:
    summary = _strip_html(item.summary)
    if summary:
        return summary[:1400]
    return item.title


def _extract_image_url(item: ElementTree.Element) -> str | None:
    for tag in [
        "{http://search.yahoo.com/mrss/}content",
        "{http://search.yahoo.com/mrss/}thumbnail",
    ]:
        media = item.find(tag)
        if media is not None:
            url = media.attrib.get("url")
            if _is_https_url(url):
                return url

    enclosure = item.find("enclosure")
    if enclosure is not None and enclosure.attrib.get("type", "").startswith("image/"):
        url = enclosure.attrib.get("url")
        if _is_https_url(url):
            return url

    description = _text(item, "description")
    match = re.search(r"<img[^>]+src=[\"']([^\"']+)[\"']", description, re.IGNORECASE)
    if match and _is_https_url(match.group(1)):
        return unescape(match.group(1))
    return None


def _resolve_news_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.netloc != "news.google.com":
        return url
    try:
        response = httpx.get(
            url,
            follow_redirects=True,
            timeout=4,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (compatible; CroxNewsMVP/0.1; "
                    "+https://localhost)"
                )
            },
        )
    except httpx.HTTPError:
        return url

    final_url = str(response.url)
    if urlparse(final_url).netloc == "news.google.com":
        return url
    return final_url


def _is_https_url(value: str | None) -> bool:
    return bool(value and value.startswith("https://"))


def _strip_html(value: str) -> str:
    decoded = unescape(value)
    without_tags = re.sub(r"<[^>]*>", " ", decoded)
    without_urls = re.sub(r"https?://\S+", " ", without_tags)
    without_fragments = re.sub(r"\b(?:href|target|rel)=\S+", " ", without_urls)
    return re.sub(r"\s+", " ", without_fragments).strip()


def _text(element: ElementTree.Element, tag: str) -> str:
    child = element.find(tag)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _parse_pub_date(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed
