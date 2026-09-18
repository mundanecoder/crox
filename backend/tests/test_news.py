import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import Request
from httpx import ASGITransport, AsyncClient

from crox.auth.clerk import ClerkIdentity, ClerkTokenVerifier
from crox.core.config import Settings
from crox.core.database import create_all_for_tests
from crox.main import create_app
from crox.users.models import PlatformRole
from crox.users.repository import UserRepository


class FakeClerkVerifier(ClerkTokenVerifier):
    calls = 0

    def verify(self, request: Request) -> ClerkIdentity:
        self.calls += 1
        token = request.headers["authorization"].removeprefix("Bearer ").strip()
        if token == "moderator":
            return ClerkIdentity(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
            )
        raise ValueError("invalid token")


class _FakeNewsResponse:
    def __enter__(self) -> "_FakeNewsResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <item>
      <title>Assam flood update</title>
      <link>https://example.com/assam-flood-update</link>
      <source url="https://example.com">Example News</source>
      <media:content url="https://example.com/flood.jpg" medium="image" />
      <pubDate>Sun, 30 Aug 2026 08:30:00 GMT</pubDate>
      <description>Latest Assam flood coverage.</description>
    </item>
  </channel>
</rss>"""


class _FakeSparseNewsResponse:
    def __enter__(self) -> "_FakeSparseNewsResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>PepsiCo Assam plant to create jobs</title>
      <link>https://example.com/pepsico-assam-jobs</link>
      <source url="https://example.com">Example News</source>
      <pubDate>Sat, 12 Sep 2026 10:19:00 GMT</pubDate>
      <description>PepsiCo Assam plant to create jobs</description>
    </item>
  </channel>
</rss>"""


class _FakeArticleResponse:
    def __enter__(self) -> "_FakeArticleResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return b"""<!doctype html>
<html>
  <head>
    <meta property="og:image" content="https://example.com/assam-plant.jpg" />
    <meta name="description" content="PepsiCo opened a new Assam plant expected to create 700 jobs and support farmers through local sourcing." />
  </head>
  <body>
    <article>
      <p>PepsiCo's Assam plant is expected to create 700 jobs while supporting nearly 5,000 farmers through local sourcing and supply partnerships.</p>
      <p>The project has been framed as an industrial and agriculture-linked investment for the state, with employment and farmer income as the main public-interest angles.</p>
    </article>
  </body>
</html>"""


class _FakeProviderResponse:
    def __init__(
        self,
        body: dict[str, object],
        *,
        should_fail: bool = False,
        status_code: int = 200,
        text: str = "",
    ) -> None:
        self._body = body
        self._should_fail = should_fail
        self.status_code = status_code
        self.text = text

    def raise_for_status(self) -> None:
        if self._should_fail:
            raise ValueError("provider failed")

    def json(self) -> dict[str, object]:
        return self._body


class NewsRouteTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "crox-test.db"
        self._settings_kwargs = {
            "database_url": f"sqlite:///{db_path}",
            "clerk_secret_key": "test-secret",
            "clerk_webhook_secret": "whsec_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "clerk_authorized_parties": ["http://localhost:3000"],
            "cors_origins": ["http://localhost:3000"],
            "azure_openai_endpoint": None,
            "azure_openai_api_key": None,
            "azure_openai_deployment": None,
            "exa_api_key": None,
            "tavily_api_key": None,
            "brave_search_api_key": None,
            "duckduckgo_news_enabled": False,
        }
        settings = Settings(
            **self._settings_kwargs,
        )
        self.verifier = FakeClerkVerifier()
        self.app = create_app(settings=settings, clerk_verifier=self.verifier)
        create_all_for_tests(self.app.state.db_engine)
        with self.app.state.db_session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            db.commit()
        self.client = AsyncClient(
            transport=ASGITransport(app=self.app),
            base_url="http://testserver",
        )

    def _configure_settings(self, **overrides: object) -> None:
        self.app.state.settings = Settings(
            **{
                **self._settings_kwargs,
                **overrides,
            }
        )

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        self._tmpdir.cleanup()

    async def test_public_news_list_reads_stored_items_only(self) -> None:
        response = await self.client.get(
            "/api/v1/news",
            params={
                "scope": "district",
                "state": "Assam",
                "district": "Kamrup Metropolitan",
                "query": "waterlogging",
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["items"], [])
        self.assertEqual(self.verifier.calls, 0)

    async def test_news_ingest_requires_moderation_permission(self) -> None:
        response = await self.client.post(
            "/api/v1/news/ingest",
            json={"scope": "india", "query": "public issues"},
        )

        self.assertEqual(response.status_code, 401)

    async def test_news_ingest_stores_classified_deduped_items(self) -> None:
        payload = {
            "scope": "district",
            "state": "Assam",
            "district": "Kamrup Metropolitan",
            "query": "waterlogging",
            "limit": 12,
        }

        with patch("crox.news.service.urlopen", return_value=_FakeNewsResponse()) as fetch:
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["fetched_count"], 1)
        self.assertEqual(body["ingested_count"], 1)
        self.assertEqual(len(body["items"]), 1)
        item = body["items"][0]
        self.assertEqual(item["title"], "Assam flood update")
        self.assertEqual(item["source_name"], "Example News")
        self.assertEqual(item["image_url"], "https://example.com/flood.jpg")
        self.assertEqual(item["category"], "floods")
        self.assertEqual(item["geography_level"], "district")
        self.assertEqual(item["detected_state"], "Assam")
        self.assertEqual(item["detected_district"], "Kamrup Metropolitan")
        self.assertEqual(item["detailed_summary"], "Latest Assam flood coverage.")
        self.assertEqual(item["classification_status"], "fallback")
        request_url = fetch.call_args.args[0].full_url
        self.assertIn("Kamrup+Metropolitan", request_url)
        self.assertIn("Assam", request_url)
        self.assertIn("India", request_url)

        with patch("crox.news.service.urlopen", return_value=_FakeNewsResponse()):
            second_response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(second_response.json()["ingested_count"], 0)

        public_response = await self.client.get(
            "/api/v1/news",
            params=payload,
        )
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(len(public_response.json()["items"]), 1)

    async def test_news_ingest_enriches_sparse_feed_items_from_article_page(self) -> None:
        payload = {
            "scope": "state",
            "state": "Assam",
            "query": "jobs",
            "limit": 12,
        }

        with patch(
            "crox.news.service.urlopen",
            side_effect=[_FakeSparseNewsResponse(), _FakeArticleResponse()],
        ) as fetch:
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["fetched_count"], 1)
        self.assertEqual(body["ingested_count"], 1)
        item = body["items"][0]
        self.assertEqual(item["image_url"], "https://example.com/assam-plant.jpg")
        self.assertIn("700 jobs", item["summary"])
        self.assertIn("5,000 farmers", item["detailed_summary"])
        request_urls = [call.args[0].full_url for call in fetch.call_args_list]
        self.assertIn("news.google.com", request_urls[0])
        self.assertEqual(request_urls[1], "https://example.com/pepsico-assam-jobs")

    async def test_news_ingest_uses_exa_before_rss_when_configured(self) -> None:
        self._configure_settings(exa_api_key="exa-key")
        payload = {
            "scope": "state",
            "state": "Assam",
            "query": "public jobs",
            "limit": 12,
        }
        exa_body = {
            "results": [
                {
                    "title": "Assam jobs programme expands",
                    "url": "https://example.com/assam-jobs-programme",
                    "publishedDate": "2026-09-16T08:00:00Z",
                    "image": "https://example.com/jobs.jpg",
                    "highlights": [
                        "The Assam jobs programme expanded public hiring and training support for district workers.",
                    ],
                }
            ]
        }

        with (
            patch(
                "crox.news.service.httpx.post",
                return_value=_FakeProviderResponse(exa_body),
            ) as search,
            patch("crox.news.service.urlopen") as rss_fetch,
        ):
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["items"][0]
        self.assertEqual(item["title"], "Assam jobs programme expands")
        self.assertEqual(item["image_url"], "https://example.com/jobs.jpg")
        self.assertIn("public hiring", item["summary"])
        self.assertEqual(item["classification_status"], "fallback")
        self.assertEqual(search.call_args.kwargs["headers"]["x-api-key"], "exa-key")
        self.assertEqual(search.call_args.kwargs["json"]["category"], "news")
        rss_fetch.assert_not_called()

    async def test_news_ingest_falls_back_to_tavily_when_exa_fails(self) -> None:
        self._configure_settings(
            exa_api_key="exa-key",
            tavily_api_key="tavily-key",
        )
        payload = {
            "scope": "india",
            "query": "public health",
            "limit": 12,
        }
        tavily_body = {
            "results": [
                {
                    "title": "India public health update",
                    "url": "https://example.com/india-health-update",
                    "content": "India public health officials announced updated service access measures across several districts.",
                    "published_date": "2026-09-17T09:15:00Z",
                    "image_url": "https://example.com/health.jpg",
                }
            ]
        }

        with (
            patch(
                "crox.news.service.httpx.post",
                side_effect=[
                    _FakeProviderResponse({}, should_fail=True),
                    _FakeProviderResponse(tavily_body),
                ],
            ) as search,
            patch("crox.news.service.urlopen") as rss_fetch,
        ):
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["items"][0]
        self.assertEqual(item["title"], "India public health update")
        self.assertEqual(item["image_url"], "https://example.com/health.jpg")
        self.assertIn("service access", item["summary"])
        self.assertEqual(search.call_count, 2)
        self.assertEqual(
            search.call_args_list[1].kwargs["headers"]["Authorization"],
            "Bearer tavily-key",
        )
        rss_fetch.assert_not_called()

    async def test_news_ingest_uses_brave_provider_when_configured(self) -> None:
        self._configure_settings(brave_search_api_key="brave-key")
        payload = {
            "scope": "india",
            "query": "public transport",
            "limit": 12,
        }
        brave_body = {
            "results": [
                {
                    "title": "Public transport project opens",
                    "url": "https://example.com/public-transport-project",
                    "description": "A new public transport project opened with updated commuter services.",
                    "page_age": "2026-09-18T07:45:00Z",
                    "thumbnail": {"src": "https://example.com/transport.jpg"},
                    "meta_url": {"hostname": "Example News"},
                }
            ]
        }

        with (
            patch(
                "crox.news.service.httpx.get",
                return_value=_FakeProviderResponse(brave_body),
            ) as search,
            patch("crox.news.service.urlopen") as rss_fetch,
        ):
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["items"][0]
        self.assertEqual(item["title"], "Public transport project opens")
        self.assertEqual(item["source_name"], "Example News")
        self.assertEqual(item["image_url"], "https://example.com/transport.jpg")
        self.assertIn("commuter services", item["summary"])
        self.assertEqual(
            search.call_args.kwargs["headers"]["X-Subscription-Token"],
            "brave-key",
        )
        self.assertEqual(search.call_args.kwargs["params"]["country"], "in")
        rss_fetch.assert_not_called()

    async def test_news_ingest_uses_duckduckgo_before_rss_without_paid_providers(self) -> None:
        self._configure_settings(duckduckgo_news_enabled=True)
        payload = {
            "scope": "state",
            "state": "Assam",
            "query": "public transport",
            "limit": 12,
        }
        instant_body = {
            "AbstractText": "",
            "RelatedTopics": [],
        }
        html_body = """
        <html>
          <body>
            <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fassam-bus-service">Assam bus service update</a>
            <a class="result__snippet">The Assam bus service update explains new public transport routes for commuters.</a>
          </body>
        </html>
        """

        with (
            patch(
                "crox.news.service.httpx.get",
                return_value=_FakeProviderResponse(instant_body),
            ) as instant_search,
            patch(
                "crox.news.service.httpx.post",
                return_value=_FakeProviderResponse({}, text=html_body),
            ) as html_search,
            patch("crox.news.service.urlopen", side_effect=OSError("blocked")) as fetch,
        ):
            response = await self.client.post(
                "/api/v1/news/ingest",
                json=payload,
                headers={"Authorization": "Bearer moderator"},
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["items"][0]
        self.assertEqual(item["title"], "Assam bus service update")
        self.assertEqual(item["url"], "https://example.com/assam-bus-service")
        self.assertIn("public transport routes", item["summary"])
        self.assertEqual(
            instant_search.call_args.kwargs["params"]["format"],
            "json",
        )
        self.assertEqual(html_search.call_args.kwargs["data"]["q"], "public transport India Assam")
        self.assertEqual(fetch.call_count, 1)


if __name__ == "__main__":
    unittest.main()
