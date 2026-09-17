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


class NewsRouteTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "crox-test.db"
        settings = Settings(
            database_url=f"sqlite:///{db_path}",
            clerk_secret_key="test-secret",
            clerk_webhook_secret="whsec_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            clerk_authorized_parties=["http://localhost:3000"],
            cors_origins=["http://localhost:3000"],
            azure_openai_endpoint=None,
            azure_openai_api_key=None,
            azure_openai_deployment=None,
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


if __name__ == "__main__":
    unittest.main()
