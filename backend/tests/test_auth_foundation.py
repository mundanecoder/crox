import tempfile
import unittest
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi import Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from svix.webhooks import Webhook

from crox.audit_logs.models import AuditLog
from crox.auth.clerk import ClerkIdentity, ClerkTokenVerifier
from crox.core.config import Settings
from crox.core.database import create_all_for_tests
from crox.issue_requests.models import IssueRequest
from crox.issues.models import Issue
from crox.main import create_app
from crox.users.models import PlatformRole
from crox.users.repository import UserRepository


class FakeClerkVerifier(ClerkTokenVerifier):
    calls = 0

    def verify(self, request: Request) -> ClerkIdentity:
        self.calls += 1
        token = request.headers["authorization"].removeprefix("Bearer ").strip()
        if token == "valid-user":
            return ClerkIdentity(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
        if token == "moderator":
            return ClerkIdentity(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
            )
        if token == "admin":
            return ClerkIdentity(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
            )
        if token == "bootstrap-admin":
            return ClerkIdentity(
                clerk_user_id="user_bootstrap_admin",
                email="first-admin@example.com",
                display_name="Bootstrap Admin",
            )
        raise ValueError("invalid token")


class AuthFoundationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "crox-test.db"
        settings = Settings(
            database_url=f"sqlite:///{db_path}",
            clerk_secret_key="test-secret",
            clerk_webhook_secret="whsec_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            bootstrap_admin_emails=["first-admin@example.com"],
            clerk_authorized_parties=["http://localhost:3000"],
            cors_origins=["http://localhost:3000"],
        )
        self.verifier = FakeClerkVerifier()
        self.app = create_app(settings=settings, clerk_verifier=self.verifier)
        create_all_for_tests(self.app.state.db_engine)
        self.client = AsyncClient(
            transport=ASGITransport(app=self.app), base_url="http://testserver"
        )

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        self._tmpdir.cleanup()

    async def test_health_is_public(self) -> None:
        response = await self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(self.verifier.calls, 0)

    async def test_openapi_is_public(self) -> None:
        response = await self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.verifier.calls, 0)

    async def test_clerk_webhook_endpoint_is_public(self) -> None:
        body, headers = self._signed_clerk_payload(
            {
                "type": "user.created",
                "data": {
                    "id": "user_webhook_public",
                    "first_name": "Webhook",
                    "last_name": "Citizen",
                    "primary_email_address_id": "email_1",
                    "email_addresses": [
                        {
                            "id": "email_1",
                            "email_address": "webhook-public@example.com",
                        }
                    ],
                },
            }
        )
        response = await self.client.post(
            "/api/v1/webhooks/clerk",
            content=body,
            headers=headers,
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(self.verifier.calls, 0)

    async def test_protected_route_rejects_missing_token(self) -> None:
        response = await self.client.get("/api/v1/users/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Missing bearer token.")

    async def test_protected_route_rejects_malformed_authorization_header(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Token valid-user"}
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Missing bearer token.")

    async def test_protected_route_rejects_invalid_token(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer nope"}
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Authentication failed.")

    async def test_current_user_is_lazy_created_from_clerk_identity(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["clerk_user_id"], "user_123")
        self.assertEqual(body["email"], "citizen@example.com")
        self.assertEqual(body["display_name"], "Crox Citizen")
        self.assertEqual(body["platform_role"], "normal_user")
        self.assertEqual(
            body["permissions"],
            ["issue:view", "issue_request:create", "issue_request:view_own"],
        )

    async def test_bootstrap_admin_email_is_lazy_created_as_admin(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer bootstrap-admin"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "first-admin@example.com")
        self.assertEqual(response.json()["platform_role"], "admin")

    async def test_current_user_reuses_existing_internal_user(self) -> None:
        first_response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )
        second_response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(first_response.json()["id"], second_response.json()["id"])

    async def test_user_can_complete_and_fetch_onboarding(self) -> None:
        payload = {
            "username": "citizen-one",
            "state": "Assam",
            "district": "Barpeta",
            "age_group": "25-34",
            "preferred_languages": ["English", "Hindi"],
            "interest_topics": ["education", "water"],
            "participation_intent": "affected",
            "help_note": "I can share local updates.",
        }

        save_response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json=payload,
            headers={"Authorization": "Bearer valid-user"},
        )
        fetch_response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(save_response.status_code, 200)
        self.assertEqual(fetch_response.status_code, 200)
        saved = save_response.json()
        fetched = fetch_response.json()
        self.assertEqual(saved["username"], "citizen-one")
        self.assertEqual(saved["state"], "Assam")
        self.assertEqual(saved["district"], "Barpeta")
        self.assertEqual(saved["age_group"], "25-34")
        self.assertEqual(saved["preferred_languages"], ["English", "Hindi"])
        self.assertEqual(saved["interest_topics"], ["education", "water"])
        self.assertEqual(saved["participation_intent"], "affected")
        self.assertEqual(saved["help_note"], "I can share local updates.")
        self.assertIsNotNone(saved["onboarding_completed_at"])
        self.assertEqual(fetched["onboarding_completed_at"], saved["onboarding_completed_at"])

    async def test_onboarding_rejects_username_already_used_by_another_user(self) -> None:
        payload = {
            "username": "dipankar",
            "state": "Assam",
            "district": "Barpeta",
            "age_group": "25-34",
            "preferred_languages": ["English"],
            "interest_topics": ["education"],
            "participation_intent": "affected",
            "help_note": "",
        }
        first_response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json=payload,
            headers={"Authorization": "Bearer valid-user"},
        )
        duplicate_response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json=payload,
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(duplicate_response.status_code, 409)
        self.assertEqual(duplicate_response.json()["detail"], "Username is already taken.")

    async def test_onboarding_normalizes_username_before_saving(self) -> None:
        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json={
                "username": "  Citizen-Two  ",
                "state": "Assam",
                "district": "Barpeta",
                "age_group": "25-34",
                "preferred_languages": ["English"],
                "interest_topics": ["education"],
                "participation_intent": "affected",
                "help_note": "",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "citizen-two")

    async def test_onboarding_requires_at_least_one_topic(self) -> None:
        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json={
                "username": "citizen-one",
                "state": "Assam",
                "district": "Barpeta",
                "age_group": "25-34",
                "preferred_languages": ["English"],
                "interest_topics": [],
                "participation_intent": "affected",
                "help_note": "",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_clerk_user_created_webhook_creates_internal_user(self) -> None:
        body, headers = self._signed_clerk_payload(
            {
                "type": "user.created",
                "data": {
                    "id": "user_from_webhook",
                    "first_name": "Webhook",
                    "last_name": "User",
                    "primary_email_address_id": "email_1",
                    "email_addresses": [
                        {
                            "id": "email_1",
                            "email_address": "from-webhook@example.com",
                        }
                    ],
                },
            }
        )

        response = await self.client.post(
            "/api/v1/webhooks/clerk", content=body, headers=headers
        )

        self.assertEqual(response.status_code, 202)
        with self.app.state.db_session_factory() as db:
            user = UserRepository(db).get_by_clerk_user_id("user_from_webhook")
            self.assertIsNotNone(user)
            assert user is not None
            self.assertEqual(user.email, "from-webhook@example.com")
            self.assertEqual(user.display_name, "Webhook User")

    async def test_clerk_user_updated_webhook_updates_internal_user(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_update_webhook",
                email="before@example.com",
                display_name="Before Name",
            )
            db.commit()

        body, headers = self._signed_clerk_payload(
            {
                "type": "user.updated",
                "data": {
                    "id": "user_update_webhook",
                    "first_name": "After",
                    "last_name": "Name",
                    "primary_email_address_id": "email_2",
                    "email_addresses": [
                        {
                            "id": "email_2",
                            "email_address": "after@example.com",
                        }
                    ],
                },
            }
        )

        response = await self.client.post(
            "/api/v1/webhooks/clerk", content=body, headers=headers
        )

        self.assertEqual(response.status_code, 202)
        with session_factory() as db:
            user = UserRepository(db).get_by_clerk_user_id("user_update_webhook")
            assert user is not None
            self.assertEqual(user.email, "after@example.com")
            self.assertEqual(user.display_name, "After Name")

    async def test_clerk_user_deleted_webhook_deletes_internal_user(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_delete_webhook",
                email="delete@example.com",
                display_name="Delete Me",
            )
            db.commit()

        body, headers = self._signed_clerk_payload(
            {"type": "user.deleted", "data": {"id": "user_delete_webhook"}}
        )

        response = await self.client.post(
            "/api/v1/webhooks/clerk", content=body, headers=headers
        )

        self.assertEqual(response.status_code, 202)
        with session_factory() as db:
            user = UserRepository(db).get_by_clerk_user_id("user_delete_webhook")
            self.assertIsNone(user)

    async def test_clerk_webhook_rejects_invalid_signature(self) -> None:
        response = await self.client.post(
            "/api/v1/webhooks/clerk",
            content=b'{"type":"user.created","data":{"id":"user_bad"}}',
            headers={
                "svix-id": "msg_bad",
                "svix-timestamp": "1700000000",
                "svix-signature": "v1,bad",
            },
        )

        self.assertEqual(response.status_code, 400)

    async def test_clerk_webhook_rejects_signed_malformed_json(self) -> None:
        body = b"{not-json"
        timestamp = datetime.now(UTC)
        signature = Webhook("whsec_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa").sign(
            "msg_bad_json", timestamp, body.decode()
        )

        response = await self.client.post(
            "/api/v1/webhooks/clerk",
            content=body,
            headers={
                "content-type": "application/json",
                "svix-id": "msg_bad_json",
                "svix-timestamp": str(int(timestamp.timestamp())),
                "svix-signature": signature,
            },
        )

        self.assertEqual(response.status_code, 400)

    async def test_normal_user_cannot_access_moderation_route(self) -> None:
        response = await self.client.get(
            "/api/v1/moderation/ping",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    def _signed_clerk_payload(
        self,
        event: dict,
    ) -> tuple[bytes, dict[str, str]]:
        body = json.dumps(event, separators=(",", ":")).encode()
        timestamp = datetime.now(UTC)
        signature = Webhook(
            "whsec_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        ).sign("msg_test", timestamp, body.decode())
        return body, {
            "content-type": "application/json",
            "svix-id": "msg_test",
            "svix-timestamp": str(int(timestamp.timestamp())),
            "svix-signature": signature,
        }

    async def test_moderator_can_access_moderation_route(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/moderation/ping",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "moderator-ok"})

    async def test_moderator_cannot_access_admin_route(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/ping",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_admin_can_access_admin_route(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/ping",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "admin-ok"})

    async def test_admin_can_list_users_for_role_management(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_target",
                email="target@example.com",
                display_name="Target User",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/users",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        users = page["items"]
        self.assertEqual(page["total"], 3)
        self.assertEqual(page["limit"], 25)
        self.assertEqual(page["offset"], 0)
        self.assertEqual(
            [user["email"] for user in users],
            ["admin@example.com", "mod@example.com", "target@example.com"],
        )
        self.assertEqual(users[0]["platform_role"], "admin")
        self.assertEqual(users[1]["platform_role"], "moderator")
        self.assertEqual(users[2]["platform_role"], "normal_user")

    async def test_admin_user_list_supports_search_role_filter_and_pagination(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod_alpha",
                email="alpha-mod@example.com",
                display_name="Alpha Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod_beta",
                email="beta-mod@example.com",
                display_name="Beta Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_citizen",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/users",
            params={
                "search": "mod",
                "platform_role": "moderator",
                "limit": 1,
                "offset": 1,
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 2)
        self.assertEqual(page["limit"], 1)
        self.assertEqual(page["offset"], 1)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(page["items"][0]["platform_role"], "moderator")

    async def test_admin_can_list_role_permission_catalog(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/roles",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        roles = {role["role"]: role for role in response.json()}
        self.assertIn("normal_user", roles)
        self.assertIn("moderator", roles)
        self.assertIn("admin", roles)
        self.assertIn("issue_request:create", roles["normal_user"]["permissions"])
        self.assertIn(
            "issue_request:review_issue_request",
            roles["moderator"]["permissions"],
        )
        self.assertIn("admin:manage_roles", roles["admin"]["permissions"])

    async def test_admin_can_update_role_permissions_used_by_route_guards(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            db.commit()

        update_response = await self.client.put(
            "/api/v1/admin/roles/moderator/permissions",
            json={"permissions": ["issue:view"]},
            headers={"Authorization": "Bearer admin"},
        )
        me_response = await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer moderator"},
        )
        queue_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["role"], "moderator")
        self.assertEqual(update_response.json()["permissions"], ["issue:view"])
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.json()["permissions"], ["issue:view"])
        self.assertEqual(queue_response.status_code, 403)

        with session_factory() as db:
            event = db.scalar(
                select(AuditLog).where(AuditLog.event_type == "role.permissions_changed")
            )
            self.assertIsNotNone(event)
            assert event is not None
            self.assertEqual(event.metadata_json["platform_role"], "moderator")
            self.assertEqual(event.metadata_json["new_permissions"], ["issue:view"])

    async def test_admin_role_must_keep_role_management_permission(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.put(
            "/api/v1/admin/roles/admin/permissions",
            json={"permissions": ["issue:view"]},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "Admin role must keep role management permission.",
        )

    async def test_role_permission_update_rejects_unknown_permission(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.put(
            "/api/v1/admin/roles/moderator/permissions",
            json={"permissions": ["issue:view", "billing:delete_everything"]},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_admin_can_assign_moderator_role(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            target = UserRepository(db).create_clerk_user(
                clerk_user_id="user_target",
                email="target@example.com",
                display_name="Target User",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            target_id = target.id
            db.commit()

        response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/platform-role",
            json={"platform_role": "moderator"},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], target_id)
        self.assertEqual(response.json()["platform_role"], "moderator")

        with session_factory() as db:
            event = db.scalar(
                select(AuditLog).where(AuditLog.target_user_id == target_id)
            )
            self.assertIsNotNone(event)
            assert event is not None
            self.assertEqual(event.event_type, "user.platform_role_changed")
            self.assertEqual(event.metadata_json["old_platform_role"], "normal_user")
            self.assertEqual(event.metadata_json["new_platform_role"], "moderator")

    async def test_admin_cannot_change_own_platform_role(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            admin_id = admin.id
            db.commit()

        response = await self.client.patch(
            f"/api/v1/admin/users/{admin_id}/platform-role",
            json={"platform_role": "normal_user"},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_moderator_cannot_assign_platform_roles(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            target = UserRepository(db).create_clerk_user(
                clerk_user_id="user_target",
                email="target@example.com",
                display_name="Target User",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            target_id = target.id
            db.commit()

        response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/platform-role",
            json={"platform_role": "admin"},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_user_can_create_and_list_own_issue_requests(self) -> None:
        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Scholarship payments delayed",
                "description": "Students in Barpeta have not received payments for six months.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "College notice and bank screenshots are available.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        mine_response = await self.client.get(
            "/api/v1/issue-requests/mine",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(create_response.status_code, 201)
        created = create_response.json()
        self.assertEqual(created["title"], "Scholarship payments delayed")
        self.assertEqual(created["status"], "submitted")
        self.assertEqual(created["latitude"], 26.322)
        self.assertEqual(created["longitude"], 91.0063)
        self.assertEqual(mine_response.status_code, 200)
        self.assertEqual(len(mine_response.json()), 1)
        self.assertEqual(mine_response.json()[0]["id"], created["id"])

    async def test_issue_request_duplicate_prescreen_marks_possible_duplicate(self) -> None:
        first_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Scholarship payments delayed in Barpeta",
                "description": "Students in Barpeta have not received scholarship payments for six months.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "College notice and bank screenshots are available.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Barpeta scholarship payments delayed",
                "description": "Scholarship payments for students in Barpeta have been delayed for six months.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.323,
                "longitude": 91.006,
                "evidence_note": "Students can provide bank screenshots and college notice.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(first_response.json()["duplicate_check_status"], "clear")
        self.assertEqual(second_response.json()["duplicate_check_status"], "possible_duplicate")
        self.assertEqual(
            second_response.json()["possible_duplicate_issue_request_id"],
            first_response.json()["id"],
        )

    async def test_issue_request_duplicate_prescreen_keeps_unrelated_request_clear(self) -> None:
        first_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Scholarship payments delayed in Barpeta",
                "description": "Students in Barpeta have not received scholarship payments for six months.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "College notice and bank screenshots are available.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Contaminated drinking water in Bengaluru ward",
                "description": "Families report cloudy water and illness after pipeline repairs.",
                "topic": "water",
                "scope": "Locality",
                "location": "Bengaluru, Karnataka",
                "latitude": 12.9716,
                "longitude": 77.5946,
                "evidence_note": "Photos and lab complaint reference are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(second_response.json()["duplicate_check_status"], "clear")
        self.assertIsNone(second_response.json()["possible_duplicate_issue_request_id"])

    async def test_user_only_lists_own_issue_requests(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            other_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other User",
            )
            db.add(
                IssueRequest(
                    creator_user_id=other_user.id,
                    title="Other user's request",
                    description="This should not appear in my list.",
                    topic="water",
                    scope="Locality",
                    location="Guwahati, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/issue-requests/mine",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    async def test_normal_user_cannot_access_issue_request_review_queue(self) -> None:
        response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_moderator_can_access_issue_request_review_queue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Queue request",
                    description="Moderators should be able to review this.",
                    topic="health",
                    scope="District",
                    location="Barpeta, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["limit"], 25)
        self.assertEqual(page["offset"], 0)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(page["items"][0]["title"], "Queue request")

    async def test_moderator_review_queue_supports_search_duplicate_filter_and_pagination(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Possible duplicate water issue",
                    description="Families reported a similar water complaint.",
                    topic="water",
                    scope="Locality",
                    location="Bengaluru, Karnataka",
                    evidence_note="",
                    duplicate_check_status="possible_duplicate",
                )
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Possible duplicate road issue",
                    description="Another road complaint in the queue.",
                    topic="roads",
                    scope="Locality",
                    location="Guwahati, Assam",
                    evidence_note="",
                    duplicate_check_status="possible_duplicate",
                )
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Clear school request",
                    description="School request should be filtered out.",
                    topic="education",
                    scope="District",
                    location="Barpeta, Assam",
                    evidence_note="",
                    duplicate_check_status="clear",
                )
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            params={
                "search": "duplicate",
                "duplicate_check_status": "possible_duplicate",
                "limit": 1,
                "offset": 1,
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 2)
        self.assertEqual(page["limit"], 1)
        self.assertEqual(page["offset"], 1)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(page["items"][0]["duplicate_check_status"], "possible_duplicate")

    async def test_moderator_can_assign_issue_request_reviewer(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            reviewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Needs assignment",
                description="This request needs a clear queue owner.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            reviewer_id = reviewer.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/assignment",
            json={"assigned_reviewer_user_id": reviewer_id},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["assigned_reviewer_user_id"], reviewer_id)

    async def test_normal_user_cannot_assign_issue_request_reviewer(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            reviewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Normal user assignment attempt",
                description="Normal users should not be able to assign reviewers.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            reviewer_id = reviewer.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/assignment",
            json={"assigned_reviewer_user_id": reviewer_id},
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_moderator_review_queue_supports_assigned_to_filter(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            reviewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            assigned_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Assigned to current reviewer",
                description="This request should appear in my assigned queue.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                evidence_note="",
                assigned_reviewer_user_id=reviewer.id,
            )
            unassigned_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Unassigned request",
                description="This request should appear only in unassigned queue.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
            )
            db.add_all([assigned_request, unassigned_request])
            db.commit()

        my_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            params={"assigned_to": "me"},
            headers={"Authorization": "Bearer moderator"},
        )
        unassigned_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            params={"assigned_to": "unassigned"},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(my_response.status_code, 200)
        self.assertEqual(unassigned_response.status_code, 200)
        self.assertEqual(my_response.json()["total"], 1)
        self.assertEqual(
            my_response.json()["items"][0]["title"],
            "Assigned to current reviewer",
        )
        self.assertEqual(unassigned_response.json()["total"], 1)
        self.assertEqual(
            unassigned_response.json()["items"][0]["title"],
            "Unassigned request",
        )

    async def test_issue_request_assignment_writes_audit_event(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            reviewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Audit assignment",
                description="Assignment changes must be auditable.",
                topic="health",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            reviewer_id = reviewer.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/assignment",
            json={"assigned_reviewer_user_id": reviewer_id},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        with session_factory() as db:
            event = db.scalar(
                select(AuditLog).where(
                    AuditLog.event_type == "issue_request.assignment_changed"
                )
            )
            self.assertIsNotNone(event)
            assert event is not None
            self.assertEqual(event.target_user_id, reviewer_id)
            self.assertEqual(event.metadata_json["issue_request_id"], request_id)
            self.assertIsNone(event.metadata_json["old_assigned_reviewer_user_id"])
            self.assertEqual(
                event.metadata_json["new_assigned_reviewer_user_id"],
                reviewer_id,
            )

    async def test_moderator_can_reject_issue_request_with_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Needs rejection",
                description="This request lacks enough public evidence.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "rejected",
                "review_reason": "Duplicate of an existing issue room.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "rejected")
        self.assertEqual(body["review_reason"], "Duplicate of an existing issue room.")
        self.assertIsNotNone(body["reviewed_at"])

    async def test_moderator_approval_publishes_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Scholarship payments delayed",
                description="Students in Barpeta have not received payments for six months.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                latitude=26.322,
                longitude=91.0063,
                evidence_note="College notice and bank screenshots are available.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "approved",
                "review_reason": "Enough location and evidence detail to open a room.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        issues_response = await self.client.get(
            "/api/v1/issues", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(review_response.status_code, 200)
        self.assertEqual(review_response.json()["status"], "approved")
        self.assertEqual(issues_response.status_code, 200)
        issues = issues_response.json()
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["title"], "Scholarship payments delayed")
        self.assertEqual(issues[0]["slug"], "scholarship-payments-delayed")
        self.assertEqual(issues[0]["source_issue_request_id"], request_id)
        self.assertEqual(issues[0]["latitude"], 26.322)
        self.assertEqual(issues[0]["longitude"], 91.0063)

    async def test_approving_issue_request_is_idempotent_for_published_issue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Duplicate approval request",
                description="This request should publish only one issue.",
                topic="water",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        payload = {
            "status": "approved",
            "review_reason": "Approved for public review.",
        }
        first_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json=payload,
            headers={"Authorization": "Bearer moderator"},
        )
        second_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json=payload,
            headers={"Authorization": "Bearer moderator"},
        )

        with session_factory() as db:
            issues = list(db.scalars(select(Issue)))

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].source_issue_request_id, request_id)

    async def test_submitted_issue_requests_are_not_public_issues(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Still pending request",
                    description="This should not become visible until moderation approves it.",
                    topic="health",
                    scope="District",
                    location="Barpeta, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/issues", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    async def test_issue_list_requires_authentication(self) -> None:
        response = await self.client.get("/api/v1/issues")

        self.assertEqual(response.status_code, 401)

    async def test_rejecting_issue_request_requires_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Reject without reason",
                description="This request should require a rejection reason.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "rejected", "review_reason": ""},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_normal_user_cannot_review_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Normal user review attempt",
                description="Normal users cannot review their own requests.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "rejected", "review_reason": "No."},
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_issue_request_create_requires_authentication(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Missing auth request",
                "description": "This should be rejected.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "",
            },
        )

        self.assertEqual(response.status_code, 401)

    async def test_issue_request_create_validates_required_fields(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "",
                "description": "Too short.",
                "topic": "",
                "scope": "",
                "location": "",
                "latitude": 91,
                "longitude": 181,
                "evidence_note": "",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
