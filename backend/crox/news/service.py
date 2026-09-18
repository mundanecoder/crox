from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
import json
import re
from typing import Callable
from urllib.parse import urlparse
from urllib.parse import urljoin
from urllib.parse import quote_plus
from urllib.parse import parse_qs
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
    provider_name: str = "rss"


@dataclass(frozen=True)
class ArticleEnrichment:
    image_url: str | None = None
    summary: str = ""
    text_summary: str = ""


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


NewsProvider = Callable[[str, NewsScope, int], list[FetchedNewsItem]]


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
        fetched_items = self._discover_items(
            search_query,
            scope=scope,
            limit=limit,
        )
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

    def _enrich_item(self, item: FetchedNewsItem) -> FetchedNewsItem:
        needs_summary = _is_weak_summary(item.summary, item.title)
        if item.image_url and not needs_summary:
            return item

        enrichment = _fetch_article_enrichment(item.url)
        next_summary = item.summary
        if needs_summary:
            next_summary = enrichment.text_summary or enrichment.summary or item.summary
        elif enrichment.text_summary and len(enrichment.text_summary) > len(item.summary):
            next_summary = enrichment.text_summary

        return FetchedNewsItem(
            title=item.title,
            url=item.url,
            source_name=item.source_name,
            source_url=item.source_url,
            image_url=item.image_url or enrichment.image_url,
            published_at=item.published_at,
            summary=next_summary,
            provider_name=item.provider_name,
        )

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
                "provider_name": item.provider_name,
            },
        )

    def _discover_items(
        self,
        query: str,
        *,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        discovered: dict[str, FetchedNewsItem] = {}
        provider_failures: list[str] = []

        providers: list[tuple[str, NewsProvider]] = []
        if self._settings.exa_api_key:
            providers.append(("exa", self._fetch_exa_items_for_provider))
        if self._settings.tavily_api_key:
            providers.append(("tavily", self._fetch_tavily_items_for_provider))
        if self._settings.brave_search_api_key:
            providers.append(("brave", self._fetch_brave_items_for_provider))
        if self._settings.duckduckgo_news_enabled:
            providers.append(("duckduckgo", self._fetch_duckduckgo_items_for_provider))

        for provider_name, provider in providers:
            try:
                provider_items = provider(query, scope, limit)
            except NewsFetchError:
                provider_failures.append(provider_name)
                continue
            for item in provider_items:
                if not item.title or not item.url:
                    continue
                discovered.setdefault(_canonical_url_key(item.url), item)
            if discovered:
                break

        if not discovered:
            try:
                for item in self._fetch_rss_items(query, scope=scope, limit=limit):
                    discovered.setdefault(_canonical_url_key(item.url), item)
            except NewsFetchError:
                if provider_failures:
                    raise NewsFetchError(
                        "Latest news could not be loaded from configured providers or RSS."
                    ) from None
                raise

        return [self._enrich_item(item) for item in list(discovered.values())[:limit]]

    def _fetch_rss_items(
        self,
        query: str,
        *,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        feed_url = self._google_news_rss_url(query, scope=scope)
        xml_bytes = self._fetch(feed_url)
        return self._parse_rss(xml_bytes)[:limit]

    def _fetch_exa_items_for_provider(
        self,
        query: str,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        return self._fetch_exa_items(query, scope=scope, limit=limit)

    def _fetch_tavily_items_for_provider(
        self,
        query: str,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        return self._fetch_tavily_items(query, scope=scope, limit=limit)

    def _fetch_brave_items_for_provider(
        self,
        query: str,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        return self._fetch_brave_items(query, scope=scope, limit=limit)

    def _fetch_duckduckgo_items_for_provider(
        self,
        query: str,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        return self._fetch_duckduckgo_items(query, limit=limit)

    def _fetch_exa_items(
        self,
        query: str,
        *,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        api_key = self._settings.exa_api_key
        if not api_key:
            return []
        response = httpx.post(
            "https://api.exa.ai/search",
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
            },
            json={
                "query": query,
                "type": "auto",
                "category": "news",
                "numResults": limit,
                "contents": {"highlights": True},
            },
            timeout=6,
        )
        try:
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise NewsFetchError("Exa news search failed.") from error

        results = body.get("results")
        if not isinstance(results, list):
            return []
        return [
            item
            for item in (
                _exa_result_to_item(result, provider_name="exa")
                for result in results[:limit]
                if isinstance(result, dict)
            )
            if item is not None
        ]

    def _fetch_tavily_items(
        self,
        query: str,
        *,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        api_key = self._settings.tavily_api_key
        if not api_key:
            return []
        response = httpx.post(
            "https://api.tavily.com/search",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            json={
                "query": query,
                "topic": "news",
                "search_depth": "basic",
                "max_results": limit,
                "include_answer": False,
                "include_raw_content": False,
                "include_images": True,
            },
            timeout=6,
        )
        try:
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise NewsFetchError("Tavily news search failed.") from error

        results = body.get("results")
        if not isinstance(results, list):
            return []
        return [
            item
            for item in (
                _tavily_result_to_item(result, provider_name="tavily")
                for result in results[:limit]
                if isinstance(result, dict)
            )
            if item is not None
        ]

    def _fetch_brave_items(
        self,
        query: str,
        *,
        scope: NewsScope,
        limit: int,
    ) -> list[FetchedNewsItem]:
        api_key = self._settings.brave_search_api_key
        if not api_key:
            return []
        response = httpx.get(
            "https://api.search.brave.com/res/v1/news/search",
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": api_key,
            },
            params={
                "q": query,
                "count": min(limit, 20),
                "country": "us" if scope == NewsScope.WORLD else "in",
                "search_lang": "en",
                "spellcheck": 0,
            },
            timeout=6,
        )
        try:
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise NewsFetchError("Brave news search failed.") from error

        results = body.get("results")
        if not isinstance(results, list):
            return []
        return [
            item
            for item in (
                _brave_result_to_item(result, provider_name="brave")
                for result in results[:limit]
                if isinstance(result, dict)
            )
            if item is not None
        ]

    def _fetch_duckduckgo_items(
        self,
        query: str,
        *,
        limit: int,
    ) -> list[FetchedNewsItem]:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; CroxNewsMVP/0.1; "
                "+https://try.croxz.in)"
            )
        }
        results: list[FetchedNewsItem] = []

        try:
            instant = httpx.get(
                "https://api.duckduckgo.com/",
                params={
                    "q": query,
                    "format": "json",
                    "no_html": "1",
                    "skip_disambig": "1",
                },
                headers=headers,
                follow_redirects=True,
                timeout=6,
            )
            if instant.status_code == 200:
                data = instant.json()
                abstract = _object_str(data.get("AbstractText"))
                abstract_url = _object_str(data.get("AbstractURL"))
                heading = _object_str(data.get("Heading"))
                if abstract and _is_https_url(abstract_url):
                    item = _duckduckgo_result_to_item(
                        {
                            "title": heading or "DuckDuckGo summary",
                            "url": abstract_url,
                            "snippet": abstract,
                        },
                        provider_name="duckduckgo",
                    )
                    if item is not None:
                        results.append(item)

                for topic in data.get("RelatedTopics") or []:
                    if len(results) >= limit:
                        break
                    if not isinstance(topic, dict):
                        continue
                    if "Topics" in topic and isinstance(topic["Topics"], list):
                        candidates = [
                            item for item in topic["Topics"] if isinstance(item, dict)
                        ]
                    else:
                        candidates = [topic]

                    for candidate in candidates:
                        if len(results) >= limit:
                            break
                        text = _object_str(candidate.get("Text"))
                        url = _object_str(candidate.get("FirstURL"))
                        item = _duckduckgo_result_to_item(
                            {
                                "title": text.split(" - ", 1)[0] if text else url,
                                "url": url,
                                "snippet": text,
                            },
                            provider_name="duckduckgo",
                        )
                        if item is not None:
                            results.append(item)
        except (httpx.HTTPError, ValueError):
            results = []

        if len(results) >= limit:
            return _dedupe_fetched_items(results)[:limit]

        try:
            html_response = httpx.post(
                "https://html.duckduckgo.com/html/",
                data={"q": query},
                headers=headers,
                follow_redirects=True,
                timeout=6,
            )
            if html_response.status_code == 200:
                results.extend(
                    _parse_duckduckgo_html_results(
                        html_response.text,
                        limit=limit,
                    )
                )
        except httpx.HTTPError:
            pass

        return _dedupe_fetched_items(results)[:limit]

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


def _exa_result_to_item(
    result: dict[str, object],
    *,
    provider_name: str,
) -> FetchedNewsItem | None:
    title = _object_str(result.get("title"))
    url = _object_str(result.get("url"))
    if not title or not _is_https_url(url):
        return None

    highlights = result.get("highlights")
    summary = ""
    if isinstance(highlights, list):
        summary = " ".join(
            _strip_html(str(highlight)) for highlight in highlights if str(highlight)
        )
    if not summary:
        summary = _object_str(result.get("summary")) or _object_str(result.get("text"))

    return FetchedNewsItem(
        title=_strip_html(title),
        url=url,
        source_name=_source_name_from_url(url),
        source_url=_source_origin(url),
        image_url=_first_https_value(
            [
                result.get("image"),
                result.get("imageUrl"),
                result.get("favicon"),
            ]
        ),
        published_at=_parse_datetime_value(
            result.get("publishedDate") or result.get("published_date")
        ),
        summary=_strip_html(summary),
        provider_name=provider_name,
    )


def _tavily_result_to_item(
    result: dict[str, object],
    *,
    provider_name: str,
) -> FetchedNewsItem | None:
    title = _object_str(result.get("title"))
    url = _object_str(result.get("url"))
    if not title or not _is_https_url(url):
        return None

    return FetchedNewsItem(
        title=_strip_html(title),
        url=url,
        source_name=_source_name_from_url(url),
        source_url=_source_origin(url),
        image_url=_first_https_value([result.get("image_url"), result.get("image")]),
        published_at=_parse_datetime_value(
            result.get("published_date") or result.get("publishedDate")
        ),
        summary=_strip_html(_object_str(result.get("content"))),
        provider_name=provider_name,
    )


def _brave_result_to_item(
    result: dict[str, object],
    *,
    provider_name: str,
) -> FetchedNewsItem | None:
    title = _object_str(result.get("title"))
    url = _object_str(result.get("url"))
    if not title or not _is_https_url(url):
        return None

    source_name = _source_name_from_url(url)
    meta_url = result.get("meta_url")
    if isinstance(meta_url, dict):
        source_name = _object_str(meta_url.get("hostname")) or source_name

    image_url = None
    thumbnail = result.get("thumbnail")
    if isinstance(thumbnail, dict):
        image_url = _first_https_value([thumbnail.get("src"), thumbnail.get("url")])

    return FetchedNewsItem(
        title=_strip_html(title),
        url=url,
        source_name=source_name,
        source_url=_source_origin(url),
        image_url=image_url,
        published_at=_parse_datetime_value(
            result.get("page_age") or result.get("published_date")
        ),
        summary=_strip_html(_object_str(result.get("description"))),
        provider_name=provider_name,
    )


def _duckduckgo_result_to_item(
    result: dict[str, object],
    *,
    provider_name: str,
) -> FetchedNewsItem | None:
    title = _strip_html(_object_str(result.get("title")))
    url = _decode_duckduckgo_redirect(_object_str(result.get("url")))
    if not title or not _is_https_url(url):
        return None

    return FetchedNewsItem(
        title=title,
        url=url,
        source_name=_source_name_from_url(url),
        source_url=_source_origin(url),
        image_url=None,
        published_at=None,
        summary=_strip_html(_object_str(result.get("snippet"))),
        provider_name=provider_name,
    )


def _parse_duckduckgo_html_results(
    html_text: str,
    *,
    limit: int,
) -> list[FetchedNewsItem]:
    results: list[FetchedNewsItem] = []
    pattern = re.compile(
        r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="(?P<href>[^"]+)"[^>]*>'
        r"(?P<title>.*?)</a>"
        r"(?:.*?<a[^>]*class=\"[^\"]*result__snippet[^\"]*\"[^>]*>"
        r"(?P<snippet>.*?)</a>)?",
        flags=re.IGNORECASE | re.DOTALL,
    )

    for match in pattern.finditer(html_text):
        item = _duckduckgo_result_to_item(
            {
                "title": unescape(match.group("title") or ""),
                "url": unescape(match.group("href") or ""),
                "snippet": unescape(match.group("snippet") or ""),
            },
            provider_name="duckduckgo",
        )
        if item is None:
            continue
        results.append(item)
        if len(results) >= limit:
            break
    return results


def _decode_duckduckgo_redirect(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
        redirect_url = parse_qs(parsed.query).get("uddg", [""])[0]
        if redirect_url:
            return unescape(redirect_url)
    return url


def _dedupe_fetched_items(items: list[FetchedNewsItem]) -> list[FetchedNewsItem]:
    deduped: dict[str, FetchedNewsItem] = {}
    for item in items:
        deduped.setdefault(_canonical_url_key(item.url), item)
    return list(deduped.values())


def _fetch_article_enrichment(url: str) -> ArticleEnrichment:
    request = Request(
        url,
        headers={
            "Accept": "text/html,application/xhtml+xml",
            "User-Agent": (
                "Mozilla/5.0 (compatible; CroxNewsMVP/0.1; "
                "+https://try.croxz.in)"
            ),
        },
    )
    try:
        with urlopen(request, timeout=5) as response:
            html = response.read().decode("utf-8", errors="ignore")
    except (OSError, UnicodeDecodeError, ValueError):
        return ArticleEnrichment()

    image_url = _absolute_https_url(
        _extract_meta_content(
            html,
            [
                "og:image",
                "twitter:image",
                "twitter:image:src",
            ],
        ),
        url,
    )
    summary = _strip_html(
        _extract_meta_content(
            html,
            [
                "og:description",
                "twitter:description",
                "description",
            ],
        )
    )
    text_summary = _extract_article_text_summary(html)
    return ArticleEnrichment(
        image_url=image_url,
        summary=summary[:700],
        text_summary=text_summary[:1400],
    )


def _extract_meta_content(html: str, names: list[str]) -> str:
    for name in names:
        escaped_name = re.escape(name)
        forward = re.search(
            (
                r"<meta\b(?=[^>]*(?:property|name)=['\"]"
                + escaped_name
                + r"['\"])[^>]*\bcontent=['\"]([^'\"]+)['\"][^>]*>"
            ),
            html,
            re.IGNORECASE,
        )
        if forward:
            return unescape(forward.group(1)).strip()

        reverse = re.search(
            (
                r"<meta\b(?=[^>]*\bcontent=['\"]([^'\"]+)['\"])[^>]*"
                r"(?:property|name)=['\"]"
                + escaped_name
                + r"['\"][^>]*>"
            ),
            html,
            re.IGNORECASE,
        )
        if reverse:
            return unescape(reverse.group(1)).strip()
    return ""


def _extract_article_text_summary(html: str) -> str:
    html = re.sub(
        r"<(script|style|noscript|svg)\b[\s\S]*?</\1>",
        " ",
        html,
        flags=re.IGNORECASE,
    )
    paragraphs = re.findall(r"<p\b[^>]*>([\s\S]*?)</p>", html, re.IGNORECASE)
    cleaned: list[str] = []
    for paragraph in paragraphs:
        text = _strip_html(paragraph)
        if len(text) < 45:
            continue
        if _looks_like_boilerplate(text):
            continue
        cleaned.append(text)
        if len(" ".join(cleaned)) >= 900:
            break
    return " ".join(cleaned)


def _looks_like_boilerplate(value: str) -> bool:
    normalized = value.lower()
    boilerplate_terms = [
        "subscribe",
        "advertisement",
        "cookie",
        "sign up",
        "all rights reserved",
        "download our app",
        "follow us",
    ]
    return any(term in normalized for term in boilerplate_terms)


def _is_weak_summary(summary: str, title: str) -> bool:
    normalized_summary = re.sub(r"\W+", " ", summary).strip().lower()
    normalized_title = re.sub(r"\W+", " ", title).strip().lower()
    if not normalized_summary:
        return True
    return normalized_summary == normalized_title


def _absolute_https_url(value: str, base_url: str) -> str | None:
    if not value:
        return None
    absolute_url = urljoin(base_url, value)
    return absolute_url if _is_https_url(absolute_url) else None


def _object_str(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _first_https_value(values: list[object]) -> str | None:
    for value in values:
        text = _object_str(value)
        if _is_https_url(text):
            return text
    return None


def _source_origin(url: str) -> str | None:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def _source_name_from_url(url: str) -> str:
    parsed = urlparse(url)
    hostname = parsed.netloc.removeprefix("www.")
    return hostname or "News source"


def _canonical_url_key(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme}://{parsed.netloc.lower()}{path}"


def _parse_datetime_value(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return _parse_pub_date(text)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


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
