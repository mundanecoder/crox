import tempfile
import unittest
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi import Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select
from svix.webhooks import Webhook

from crox.audit_logs.models import AuditLog
from crox.auth.clerk import ClerkIdentity, ClerkTokenVerifier
from crox.authz.models import RolePermission
from crox.authz.policy import DEFAULT_ROLE_PERMISSIONS
from crox.capabilities.models import CapabilityScopeType, UserCapability, UserCapabilityGrant
from crox.core.config import Settings
from crox.core.database import create_all_for_tests
from crox.core.rate_limit import RateLimitResult
from crox.issue_requests.models import (
    IssueClipPolicy,
    IssueCommentPolicy,
    IssueCreatorIdentityPolicy,
    IssueEvidencePolicy,
    IssueOwnershipMode,
    IssueRequest,
    IssueRequestAttachment,
    IssueRequestAttachmentEvent,
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    IssueRequestStorageCleanupStatus,
    IssueRequestEvidenceReasonCode,
    IssueRequestRetentionStatus,
    IssueRequestStatus,
    IssueRequestTombstoneReason,
)
from crox.moderators.models import (
    ModeratorAction,
    ModeratorAssignment,
    ModeratorAssignmentStatus,
)
from crox.issues.models import (
    Issue,
    IssueComment,
    IssueCommentStatus,
    IssueHelpApplicationStatus,
    IssueRoomAffectedMarker,
    IssueRoomWatch,
    IssueStatus,
    IssueVideoUpdate,
    IssueVideoUpdateReport,
    IssueVideoUpdateReportReason,
    IssueVideoUpdateStatus,
)
from crox.issues.repository import IssueRepository
from crox.main import create_app
from crox.notifications.models import Notification, NotificationType
from crox.participation.models import (
    ActionCategory,
    AllowanceMode,
    ParticipationAccount,
    ParticipationAllowancePolicy,
    ParticipationPolicyVersion,
    TrustLevel,
)
from crox.participation.config import COMMENT_POLICIES, CURRENT_POLICY_VERSION
from crox.storage import PresignedUpload
from crox.users.models import AccountStatus, PlatformRole, ProfileFollow, User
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
                avatar_url="https://img.clerk.test/citizen.png",
            )
        if token == "creator-user":
            return ClerkIdentity(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
        if token == "other-user":
            return ClerkIdentity(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
        if token == "third-user":
            return ClerkIdentity(
                clerk_user_id="user_third",
                email="third@example.com",
                display_name="Third Citizen",
            )
        if token == "fourth-user":
            return ClerkIdentity(
                clerk_user_id="user_fourth",
                email="fourth@example.com",
                display_name="Fourth Citizen",
            )
        if token == "fifth-user":
            return ClerkIdentity(
                clerk_user_id="user_fifth",
                email="fifth@example.com",
                display_name="Fifth Citizen",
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


class FakeStorageSigner:
    def __init__(self) -> None:
        self.uploaded_objects: dict[str, bytes] = {}

    def create_upload_url(
        self,
        *,
        storage_key: str,
        content_type: str,
        expires_in_seconds: int,
    ) -> PresignedUpload:
        return PresignedUpload(
            upload_url=f"https://storage.test/{storage_key}",
            method="PUT",
            headers={"Content-Type": content_type},
            expires_in_seconds=expires_in_seconds,
        )

    def create_download_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        return f"https://download.test/{storage_key}?expires={expires_in_seconds}"

    def upload_object(
        self,
        *,
        storage_key: str,
        content_type: str,
        body: bytes,
    ) -> None:
        self.uploaded_objects[storage_key] = body


class FakeRateLimiter:
    def __init__(self) -> None:
        self.allowed = True
        self.retry_after_seconds: int | None = None
        self.calls: list[dict[str, object]] = []

    def check(
        self,
        *,
        key: str,
        limit: int,
        window_seconds: int,
    ) -> RateLimitResult:
        self.calls.append(
            {
                "key": key,
                "limit": limit,
                "window_seconds": window_seconds,
            }
        )
        return RateLimitResult(
            allowed=self.allowed,
            count=limit + 1 if not self.allowed else 1,
            limit=limit,
            retry_after_seconds=self.retry_after_seconds,
        )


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
        self.rate_limiter = FakeRateLimiter()
        self.app = create_app(
            settings=settings,
            clerk_verifier=self.verifier,
            storage_signer=FakeStorageSigner(),
            rate_limiter=self.rate_limiter,
        )
        create_all_for_tests(self.app.state.db_engine)
        self.client = AsyncClient(
            transport=ASGITransport(app=self.app), base_url="http://testserver"
        )

    async def asyncTearDown(self) -> None:
        await self.client.aclose()
        self._tmpdir.cleanup()

    def _add_image_evidence(
        self,
        issue_request_id: str,
        *,
        uploader_user_id: str,
        count: int = 2,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            for index in range(count):
                db.add(
                    IssueRequestAttachment(
                        issue_request_id=issue_request_id,
                        uploader_user_id=uploader_user_id,
                        attachment_type=IssueRequestAttachmentType.IMAGE,
                        file_name=f"evidence-{index + 1}.jpg",
                        content_type="image/jpeg",
                        size_bytes=1024 + index,
                        storage_key=(
                            f"issue-requests/{issue_request_id}/"
                            f"evidence-{index + 1}.jpg"
                        ),
                    )
                )
            db.commit()

    async def _upload_image_evidence(
        self,
        issue_request_id: str,
        *,
        token: str = "valid-user",
        count: int = 2,
    ) -> None:
        for index in range(count):
            response = await self.client.post(
                f"/api/v1/issue-requests/{issue_request_id}/attachments/upload",
                params={"file_name": f"evidence-{index + 1}.jpg"},
                content=f"image-{index + 1}".encode(),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "image/jpeg",
                },
            )
            self.assertEqual(response.status_code, 201)

    def _grant_clip_upload_access(self, user_id: str) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            admin = UserRepository(db).get_by_clerk_user_id("user_admin")
            if admin is None:
                admin = UserRepository(db).create_clerk_user(
                    clerk_user_id="user_admin",
                    email="admin@example.com",
                    display_name="Crox Admin",
                    platform_role=PlatformRole.ADMIN,
                )
            db.add(
                UserCapabilityGrant(
                    user_id=user_id,
                    capability=UserCapability.ISSUE_VIDEO_CREATE.value,
                    scope_type=CapabilityScopeType.GLOBAL.value,
                    granted_by_admin_id=admin.id,
                    reason="Trusted clip contributor for tests.",
                )
            )
            db.commit()

    def _assign_moderator_scope(
        self,
        moderator_user_id: str,
        admin_user_id: str,
        *,
        state: str = "Assam",
        district: str | None = None,
        topics: list[str] | None = None,
        allowed_actions: list[str] | None = None,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            db.add(
                ModeratorAssignment(
                    user_id=moderator_user_id,
                    assigned_by_admin_id=admin_user_id,
                    state=state,
                    district=district,
                    topics=topics or [],
                    allowed_actions=allowed_actions
                    or [
                        ModeratorAction.CREATE_ISSUE_REQUESTS.value,
                        ModeratorAction.REVIEW_ISSUE_REQUESTS.value,
                    ],
                )
            )
            db.commit()

    async def test_health_is_public(self) -> None:
        response = await self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertEqual(self.verifier.calls, 0)

    async def test_openapi_is_public(self) -> None:
        response = await self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.verifier.calls, 0)

    async def test_startup_seeds_permission_and_participation_policy_catalogs(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            db.execute(delete(ParticipationAllowancePolicy))
            db.execute(delete(ParticipationPolicyVersion))
            db.execute(delete(RolePermission))
            db.commit()

        async with self.app.router.lifespan_context(self.app):
            pass
        async with self.app.router.lifespan_context(self.app):
            pass

        with session_factory() as db:
            role_permissions = list(db.scalars(select(RolePermission)))
            expected_role_permission_count = sum(
                len(permissions) for permissions in DEFAULT_ROLE_PERMISSIONS.values()
            )
            version = db.scalar(
                select(ParticipationPolicyVersion).where(
                    ParticipationPolicyVersion.version == CURRENT_POLICY_VERSION
                )
            )
            assert version is not None
            allowance_policies = list(
                db.scalars(
                    select(ParticipationAllowancePolicy).where(
                        ParticipationAllowancePolicy.policy_version_id == version.id
                    )
                )
            )

        self.assertEqual(len(role_permissions), expected_role_permission_count)
        self.assertEqual(len(allowance_policies), len(COMMENT_POLICIES))
        self.assertEqual(
            {
                (policy.trust_level, policy.action_category)
                for policy in allowance_policies
            },
            {
                (policy.trust_level, policy.action_category)
                for policy in COMMENT_POLICIES.values()
            },
        )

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

    async def test_protected_route_auth_failure_includes_cors_header(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            headers={"Origin": "http://localhost:3000"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:3000",
        )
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
            ["issue:view", "issue_request:view_own"],
        )

    async def test_admin_policy_can_disable_normal_user_issue_requests(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        update_response = await self.client.put(
            "/api/v1/admin/roles/normal_user/permissions",
            json={"permissions": ["issue:view", "issue_request:view_own"]},
            headers={"Authorization": "Bearer admin"},
        )
        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Launch disabled request",
                "description": "Normal users should not create issue requests while launch policy is paused.",
                "topic": "roads",
                "scope": "District",
                "state": "Assam",
                "district": "Barpeta",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "Evidence exists.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(update_response.status_code, 200)
        self.assertNotIn("issue_request:create", update_response.json()["permissions"])
        self.assertEqual(create_response.status_code, 403)

    async def test_bootstrap_admin_email_is_lazy_created_as_super_admin(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer bootstrap-admin"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "first-admin@example.com")
        self.assertEqual(response.json()["platform_role"], "super_admin")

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

    async def test_current_user_response_includes_follow_counts(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            current_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            follower = UserRepository(db).create_clerk_user(
                clerk_user_id="follower_user",
                email="follower@example.com",
                display_name="Follower User",
            )
            followed = UserRepository(db).create_clerk_user(
                clerk_user_id="followed_user",
                email="followed@example.com",
                display_name="Followed User",
            )
            db.add_all(
                [
                    ProfileFollow(
                        follower_user_id=follower.id,
                        followed_user_id=current_user.id,
                    ),
                    ProfileFollow(
                        follower_user_id=current_user.id,
                        followed_user_id=followed.id,
                    ),
                ]
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["follower_count"], 1)
        self.assertEqual(response.json()["following_count"], 1)

    async def test_current_user_exposes_article_19_comment_acknowledgement(self) -> None:
        response = await self.client.get(
            "/api/v1/users/me", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["article_19_comment_acknowledged_at"])

    async def test_user_can_privately_read_civic_credit_summary_and_history(self) -> None:
        summary = await self.client.get(
            "/api/v1/participation/me",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )
        history = await self.client.get(
            "/api/v1/participation/me/ledger?category=comment&limit=10",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.json()["policy_version"], "uat-2026-09-v2")
        self.assertEqual(summary.json()["allowances"][0]["label"], "Comment allowance")
        self.assertNotIn("reason_note", summary.text)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()["items"][0]["entry_type"], "opening")
        self.assertNotIn("actor_user_id", history.text)

    async def test_civic_credit_routes_require_authentication(self) -> None:
        summary = await self.client.get("/api/v1/participation/me")
        history = await self.client.get("/api/v1/participation/me/ledger")

        self.assertEqual(summary.status_code, 401)
        self.assertEqual(history.status_code, 401)

    async def test_civic_credit_history_rejects_an_invalid_cursor(self) -> None:
        response = await self.client.get(
            "/api/v1/participation/me/ledger?cursor=not-a-cursor",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"], "Invalid participation ledger cursor.")

        malformed_base64 = await self.client.get(
            "/api/v1/participation/me/ledger?cursor=%25%25%25%25",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )
        mixed_timezones = await self.client.get(
            "/api/v1/participation/me/ledger"
            "?start_at=2026-09-01T00:00:00&end_at=2026-09-02T00:00:00Z",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(malformed_base64.status_code, 422)
        self.assertEqual(mixed_timezones.status_code, 200)

    async def test_user_can_acknowledge_article_19_comment_rules_once(self) -> None:
        first_response = await self.client.put(
            "/api/v1/users/me/article-19-comment-acknowledgement",
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.put(
            "/api/v1/users/me/article-19-comment-acknowledgement",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        first_timestamp = first_response.json()["article_19_comment_acknowledged_at"]
        second_timestamp = second_response.json()["article_19_comment_acknowledged_at"]
        self.assertIsNotNone(first_timestamp)
        self.assertEqual(second_timestamp, first_timestamp)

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

    async def test_onboarding_accepts_new_participation_model(self) -> None:
        payload = {
            "username": "citizen-three",
            "state": "Assam",
            "district": "Kamrup Metropolitan",
            "age_group": "25-34",
            "preferred_languages": ["English", "Hindi"],
            "interest_topics": ["public-interest"],
            "participation_intent": "follow",
            "participation_intents": ["follow", "share", "expertise"],
            "profession": "Civil engineer",
            "help_note": "Wants to use Croxz for: Follow what's happening, Share what you see, Share expertise.",
        }

        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json=payload,
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["participation_intent"], "follow")
        self.assertEqual(body["participation_intents"], ["follow", "share", "expertise"])
        self.assertEqual(body["profession"], "Civil engineer")

    async def test_onboarding_rejects_invalid_participation_intents(self) -> None:
        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json={
                "username": "citizen-four",
                "state": "Assam",
                "district": "Barpeta",
                "age_group": "25-34",
                "preferred_languages": ["English", "Hindi"],
                "interest_topics": ["public-interest"],
                "participation_intent": "follow",
                "participation_intents": ["follow", "random_role"],
                "help_note": "Wants to use Croxz for: Follow what's happening.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_onboarding_keeps_legacy_participation_payload_compatible(self) -> None:
        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json={
                "username": "citizen-five",
                "state": "Assam",
                "district": "Barpeta",
                "age_group": "25-34",
                "preferred_languages": ["English"],
                "interest_topics": ["education"],
                "participation_intent": "affected",
                "help_note": "I can report local updates.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["participation_intent"], "affected")
        self.assertEqual(body["participation_intents"], [])
        self.assertIsNone(body["profession"])

    async def test_onboarding_rejects_username_already_used_by_another_user(self) -> None:
        payload = {
            "username": "dipankar",
            "state": "Assam",
            "district": "Barpeta",
            "age_group": "25-34",
            "preferred_languages": ["English"],
            "interest_topics": ["education"],
            "participation_intent": "affected",
            "help_note": "I can report local updates.",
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
                "help_note": "I can report local updates.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "citizen-two")

    async def test_public_profile_can_be_loaded_by_username_without_auth(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_public_profile",
                email="dipankar@example.com",
                display_name="Dipankar Laskar",
            )
            user.username = "dipankar"
            user.state = "Assam"
            user.district = "Kamrup Metropolitan"
            user.preferred_languages = ["English", "Assamese"]
            user.interest_topics = ["roads", "water"]
            user.participation_intent = "issue_requester"
            user.help_note = "I track public issues around Guwahati."
            db.add(user)
            db.flush()
            issue = Issue(
                creator_user_id=user.id,
                slug="profile-public-issue",
                title="Profile public issue",
                description="Public profile should show safe contribution counts.",
                topic="roads",
                scope="District",
                location="Hatigaon",
                evidence_note="",
            )
            db.add(issue)
            db.flush()
            db.add(
                IssueComment(
                    issue_id=issue.id,
                    author_user_id=user.id,
                    body="This public comment should count on the profile.",
                    status=IssueCommentStatus.VISIBLE,
                )
            )
            db.commit()

        response = await self.client.get("/api/v1/users/profiles/dipankar")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["handle"], "dipankar")
        self.assertEqual(body["display_name"], "Dipankar Laskar")
        self.assertEqual(body["state"], "Assam")
        self.assertEqual(body["district"], "Kamrup Metropolitan")
        self.assertEqual(body["preferred_languages"], ["English", "Assamese"])
        self.assertEqual(body["interest_topics"], ["roads", "water"])
        self.assertEqual(body["issue_count"], 1)
        self.assertEqual(body["comment_count"], 1)
        self.assertIsNone(body["email"])
        self.assertEqual(self.verifier.calls, 0)

    async def test_user_settings_can_hide_public_profile_fields(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "citizen-one"
            user.state = "Assam"
            user.district = "Barpeta"
            user.preferred_languages = ["English", "Assamese"]
            user.interest_topics = ["roads", "water"]
            user.participation_intent = "volunteer"
            user.help_note = "I can report local updates."
            db.add(user)
            db.commit()

        update_response = await self.client.put(
            "/api/v1/users/me/settings",
            json={
                "username": "citizen-one",
                "show_email_on_profile": True,
                "show_location_on_profile": False,
                "show_languages_on_profile": False,
                "show_topics_on_profile": False,
                "show_participation_intent_on_profile": False,
                "show_help_note_on_profile": False,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/users/profiles/citizen-one")

        self.assertEqual(update_response.status_code, 200)
        self.assertTrue(update_response.json()["show_email_on_profile"])
        self.assertEqual(public_response.status_code, 200)
        body = public_response.json()
        self.assertEqual(body["email"], "citizen@example.com")
        self.assertIsNone(body["state"])
        self.assertIsNone(body["district"])
        self.assertEqual(body["preferred_languages"], [])
        self.assertEqual(body["interest_topics"], [])
        self.assertIsNone(body["participation_intent"])
        self.assertIsNone(body["help_note"])

    async def test_user_settings_can_hide_clerk_display_name_on_public_profile(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Actual Clerk Name",
            )
            user.username = "citizen-one"
            db.add(user)
            db.commit()

        update_response = await self.client.put(
            "/api/v1/users/me/settings",
            json={
                "username": "citizen-one",
                "show_display_name_on_profile": False,
                "show_email_on_profile": False,
                "show_location_on_profile": True,
                "show_languages_on_profile": True,
                "show_topics_on_profile": True,
                "show_participation_intent_on_profile": True,
                "show_help_note_on_profile": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/users/profiles/citizen-one")

        self.assertEqual(update_response.status_code, 200)
        self.assertFalse(update_response.json()["show_display_name_on_profile"])
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["display_name"], "citizen-one")

    async def test_hidden_clerk_display_name_uses_handle_on_public_issue_surfaces(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Actual Clerk Name",
            )
            user.username = "citizen-one"
            user.show_display_name_on_profile = False
            issue = Issue(
                creator_user_id=user.id,
                slug="hidden-name-issue",
                title="Hidden name issue",
                description="Public issue surfaces should not expose the real name.",
                topic="roads",
                scope="District",
                location="Hatigaon, Assam",
                evidence_note="",
                show_creator_name=True,
            )
            db.add(issue)
            db.flush()
            db.add(
                IssueComment(
                    issue_id=issue.id,
                    author_user_id=user.id,
                    body="This public comment should show my handle only.",
                    status=IssueCommentStatus.VISIBLE,
                )
            )
            db.commit()

        response = await self.client.get("/api/v1/issues/hidden-name-issue")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["creator_display_name"], "citizen-one")
        self.assertEqual(body["comments"][0]["author_display_name"], "citizen-one")
        activity_actor_names = [
            item["actor_display_name"]
            for item in body["activity_items"]
            if item["actor_display_name"] is not None
        ]
        self.assertIn("citizen-one", activity_actor_names)
        self.assertNotIn("Actual Clerk Name", activity_actor_names)

    async def test_private_profile_hides_public_activity_and_details(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "citizen-one"
            user.state = "Assam"
            user.district = "Barpeta"
            user.preferred_languages = ["English", "Assamese"]
            user.interest_topics = ["roads", "water"]
            user.participation_intent = "volunteer"
            user.help_note = "I can report local updates."
            db.add(user)
            db.flush()
            issue = Issue(
                creator_user_id=user.id,
                slug="private-profile-issue",
                title="Private profile issue",
                description="Public activity should be hidden when profile is private.",
                topic="roads",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="Public evidence note.",
            )
            db.add(issue)
            db.flush()
            db.add(
                IssueComment(
                    issue_id=issue.id,
                    author_user_id=user.id,
                    body="This public comment should not count on a private profile.",
                    status=IssueCommentStatus.VISIBLE,
                )
            )
            db.commit()

        update_response = await self.client.put(
            "/api/v1/users/me/settings",
            json={
                "username": "citizen-one",
                "profile_visibility": "private",
                "show_email_on_profile": True,
                "show_location_on_profile": True,
                "show_languages_on_profile": True,
                "show_topics_on_profile": True,
                "show_participation_intent_on_profile": True,
                "show_help_note_on_profile": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/users/profiles/citizen-one")

        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["profile_visibility"], "private")
        self.assertEqual(public_response.status_code, 200)
        body = public_response.json()
        self.assertEqual(body["profile_visibility"], "private")
        self.assertIsNone(body["email"])
        self.assertIsNone(body["state"])
        self.assertIsNone(body["district"])
        self.assertEqual(body["preferred_languages"], [])
        self.assertEqual(body["interest_topics"], [])
        self.assertIsNone(body["participation_intent"])
        self.assertIsNone(body["help_note"])
        self.assertEqual(body["issue_count"], 0)
        self.assertEqual(body["comment_count"], 0)

    async def test_user_can_follow_and_unfollow_public_profile(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            target = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            target.username = "citizen-one"
            db.add(target)
            db.commit()

        follow_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/follow",
            headers={"Authorization": "Bearer other-user"},
        )
        repeat_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/follow",
            headers={"Authorization": "Bearer other-user"},
        )
        relationship_response = await self.client.get(
            "/api/v1/users/profiles/citizen-one/relationship",
            headers={"Authorization": "Bearer other-user"},
        )
        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer valid-user"},
        )
        unfollow_response = await self.client.delete(
            "/api/v1/users/profiles/citizen-one/follow",
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(follow_response.status_code, 200)
        self.assertTrue(follow_response.json()["is_following"])
        self.assertEqual(follow_response.json()["follower_count"], 1)
        self.assertEqual(repeat_response.status_code, 200)
        self.assertEqual(repeat_response.json()["follower_count"], 1)
        self.assertEqual(relationship_response.status_code, 200)
        self.assertTrue(relationship_response.json()["is_following"])
        self.assertEqual(notifications_response.status_code, 200)
        self.assertEqual(notifications_response.json()["unread_count"], 1)
        self.assertEqual(
            notifications_response.json()["items"][0]["notification_type"],
            "profile_followed",
        )
        self.assertEqual(unfollow_response.status_code, 200)
        self.assertFalse(unfollow_response.json()["is_following"])
        self.assertEqual(unfollow_response.json()["follower_count"], 0)

    async def test_user_cannot_follow_self_or_private_profile(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            viewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            viewer.username = "citizen-one"
            private_user = UserRepository(db).create_clerk_user(
                clerk_user_id="private_user",
                email="private@example.com",
                display_name="Private User",
            )
            private_user.username = "private-user"
            private_user.profile_visibility = "private"
            db.add_all([viewer, private_user])
            db.commit()

        self_follow_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/follow",
            headers={"Authorization": "Bearer valid-user"},
        )
        private_follow_response = await self.client.post(
            "/api/v1/users/profiles/private-user/follow",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(self_follow_response.status_code, 400)
        self.assertEqual(private_follow_response.status_code, 403)
        self.assertEqual(
            private_follow_response.json()["detail"], "This profile is private."
        )

    async def test_user_can_request_contact_with_public_profile(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            recipient = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            recipient.username = "citizen-one"
            requester = UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            requester.username = "other-user"
            db.add_all([recipient, requester])
            db.commit()

        create_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/contact-requests",
            json={"message": "I can help with local evidence collection."},
            headers={"Authorization": "Bearer other-user"},
        )
        duplicate_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/contact-requests",
            json={"message": "Second request should reuse the pending request."},
            headers={"Authorization": "Bearer other-user"},
        )
        inbox_response = await self.client.get(
            "/api/v1/users/me/contact-requests",
            headers={"Authorization": "Bearer valid-user"},
        )
        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["requester_handle"], "other-user")
        self.assertEqual(create_response.json()["status"], "pending")
        self.assertEqual(duplicate_response.status_code, 201)
        self.assertEqual(duplicate_response.json()["id"], create_response.json()["id"])
        self.assertEqual(inbox_response.status_code, 200)
        self.assertEqual(inbox_response.json()["total"], 1)
        self.assertEqual(inbox_response.json()["items"][0]["requester_handle"], "other-user")
        self.assertEqual(notifications_response.status_code, 200)
        self.assertEqual(notifications_response.json()["unread_count"], 1)
        self.assertEqual(
            notifications_response.json()["items"][0]["notification_type"],
            "profile_contact_requested",
        )

    async def test_user_cannot_request_contact_with_self_or_private_profile(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            viewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            viewer.username = "citizen-one"
            private_user = UserRepository(db).create_clerk_user(
                clerk_user_id="private_user",
                email="private@example.com",
                display_name="Private User",
            )
            private_user.username = "private-user"
            private_user.profile_visibility = "private"
            db.add_all([viewer, private_user])
            db.commit()

        self_request_response = await self.client.post(
            "/api/v1/users/profiles/citizen-one/contact-requests",
            json={"message": "Self contact request."},
            headers={"Authorization": "Bearer valid-user"},
        )
        private_request_response = await self.client.post(
            "/api/v1/users/profiles/private-user/contact-requests",
            json={"message": "Private profile request."},
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(self_request_response.status_code, 400)
        self.assertEqual(private_request_response.status_code, 403)

    async def test_username_can_only_change_once_every_30_days(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "citizen-one"
            user.username_updated_at = datetime.now(UTC)
            db.add(user)
            db.commit()

        response = await self.client.put(
            "/api/v1/users/me/settings",
            json={
                "username": "citizen-two",
                "show_email_on_profile": False,
                "show_location_on_profile": True,
                "show_languages_on_profile": True,
                "show_topics_on_profile": True,
                "show_participation_intent_on_profile": True,
                "show_help_note_on_profile": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"],
            "Username can only be changed once every 30 days.",
        )

    async def test_username_can_change_after_30_days(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "citizen-one"
            user.username_updated_at = datetime.now(UTC) - timedelta(days=31)
            db.add(user)
            db.commit()

        response = await self.client.put(
            "/api/v1/users/me/settings",
            json={
                "username": "citizen-two",
                "show_email_on_profile": False,
                "show_location_on_profile": True,
                "show_languages_on_profile": True,
                "show_topics_on_profile": True,
                "show_participation_intent_on_profile": True,
                "show_help_note_on_profile": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "citizen-two")
        self.assertIsNotNone(response.json()["username_updated_at"])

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
                "help_note": "I can report local updates.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_onboarding_rejects_blank_required_fields(self) -> None:
        response = await self.client.put(
            "/api/v1/users/me/onboarding",
            json={
                "username": "     ",
                "state": "Assam",
                "district": "     ",
                "age_group": "25-34",
                "preferred_languages": ["English", "   "],
                "interest_topics": ["   "],
                "participation_intent": "   ",
                "help_note": "          ",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_issue_request_records_requested_help_types(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Waterlogging near Hatigaon market",
                "description": "Residents need review because the road floods after rain.",
                "topic": "water",
                "scope": "District",
                "location": "Hatigaon, Assam",
                "latitude": 26.1319,
                "longitude": 91.7862,
                "evidence_note": "Photos from the market road.",
                "show_creator_name": False,
                "requested_help_types": [
                    "legal_help",
                    "media_coverage",
                    "subject_expert",
                ],
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(
            body["requested_help_types"],
            ["legal_help", "media_coverage", "subject_expert"],
        )
        self.assertEqual(body["approved_help_types"], [])

    async def test_issue_request_records_issue_brief_fields(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Waterlogging near Hatigaon market",
                "description": (
                    "Residents and shopkeepers report repeated flooding across "
                    "the market road after rain, blocking access to transport, "
                    "school routes, and nearby clinics."
                ),
                "topic": "water",
                "room_type": "policy",
                "room_intent": "policy_understanding",
                "issue_type": "public_safety_risk",
                "short_summary": "Repeated waterlogging blocks a public market road.",
                "urgency_level": "high",
                "why_now": "The flooding has returned this week and traffic is being diverted.",
                "public_interest_reason": (
                    "The road is a shared public route used by commuters, "
                    "students, patients, and local businesses."
                ),
                "affected_groups": ["residents", "commuters", "students"],
                "affected_scope": "Daily market traffic, school routes, and nearby clinic access.",
                "impact_started_at": "After this week's heavy rain",
                "is_recurring": True,
                "responsible_parties": [
                    "Guwahati Municipal Corporation",
                    "Public Works Department",
                ],
                "prior_complaint_reference": "Local ward complaint from August",
                "official_document_note": "No official document is available yet.",
                "desired_outcomes": ["inspection", "repair", "public_reply"],
                "first_public_action": (
                    "Publish the issue room and ask the responsible departments for a public response."
                ),
                "supporting_links": ["https://example.com/waterlogging-report"],
                "scope": "District",
                "state": "Assam",
                "district": "Guwahati",
                "location": "Hatigaon, Assam",
                "latitude": 26.1319,
                "longitude": 91.7862,
                "evidence_note": "Photos from the market road.",
                "show_creator_name": False,
                "requested_help_types": ["local_verification"],
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["room_type"], "policy")
        self.assertEqual(body["room_intent"], "policy_understanding")
        self.assertEqual(body["issue_type"], "public_safety_risk")
        self.assertEqual(
            body["short_summary"], "Repeated waterlogging blocks a public market road."
        )
        self.assertEqual(body["urgency_level"], "high")
        self.assertEqual(
            body["why_now"],
            "The flooding has returned this week and traffic is being diverted.",
        )
        self.assertIn("shared public route", body["public_interest_reason"])
        self.assertEqual(
            body["affected_groups"], ["residents", "commuters", "students"]
        )
        self.assertEqual(body["impact_started_at"], "After this week's heavy rain")
        self.assertTrue(body["is_recurring"])
        self.assertEqual(
            body["responsible_parties"],
            ["Guwahati Municipal Corporation", "Public Works Department"],
        )
        self.assertEqual(
            body["desired_outcomes"], ["inspection", "repair", "public_reply"]
        )
        self.assertEqual(
            body["supporting_links"], ["https://example.com/waterlogging-report"]
        )
        issues_response = await self.client.get(
            "/api/v1/issues", headers={"Authorization": "Bearer valid-user"}
        )
        self.assertEqual(issues_response.status_code, 200)
        issues = issues_response.json()
        self.assertEqual(issues[0]["room_type"], "policy")
        self.assertEqual(issues[0]["room_intent"], "policy_understanding")

    async def test_issue_request_rejects_invalid_issue_brief_fields(self) -> None:
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Waterlogging near Hatigaon market",
                "description": (
                    "Residents and shopkeepers report repeated flooding across "
                    "the market road after rain, blocking access to transport, "
                    "school routes, and nearby clinics."
                ),
                "topic": "water",
                "issue_type": "not_a_supported_type",
                "short_summary": "Too short.",
                "urgency_level": "very_urgent",
                "why_now": "Too short.",
                "public_interest_reason": "Too short.",
                "scope": "District",
                "state": "Assam",
                "location": "Hatigaon, Assam",
                "latitude": 26.1319,
                "longitude": 91.7862,
                "evidence_note": "Photos from the market road.",
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_issue_request_approval_requires_two_image_evidence_files(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
                avatar_url="https://img.clerk.test/citizen.png",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Evidence required issue",
                description="This request needs image proof before public approval.",
                topic="water",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Only text evidence is not enough.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Trying approval."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "At least two evidence images are required before approval. "
            "This request has 0 reviewable image files.",
        )

    async def test_non_image_evidence_does_not_satisfy_issue_approval_requirement(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Mixed evidence issue",
                description="This request has several files but not enough image proof.",
                topic="water",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="One image, one video and one PDF were attached.",
            )
            db.add(issue_request)
            db.flush()
            attachments = [
                IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=normal_user.id,
                    attachment_type=IssueRequestAttachmentType.IMAGE,
                    file_name="waterlogging.jpg",
                    content_type="image/jpeg",
                    size_bytes=1024,
                    storage_key=f"issue-requests/{issue_request.id}/waterlogging.jpg",
                ),
                IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=normal_user.id,
                    attachment_type=IssueRequestAttachmentType.VIDEO,
                    file_name="waterlogging-video.mp4",
                    content_type="video/mp4",
                    size_bytes=2048,
                    storage_key=(
                        f"issue-requests/{issue_request.id}/waterlogging-video.mp4"
                    ),
                ),
                IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=normal_user.id,
                    attachment_type=IssueRequestAttachmentType.DOCUMENT,
                    file_name="complaint.pdf",
                    content_type="application/pdf",
                    size_bytes=4096,
                    storage_key=f"issue-requests/{issue_request.id}/complaint.pdf",
                ),
            ]
            db.add_all(attachments)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Trying approval."},
            headers={"Authorization": "Bearer moderator"},
        )
        feed_response = await self.client.get("/api/v1/issues")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "At least two evidence images are required before approval. "
            "This request has 1 reviewable image files.",
        )
        self.assertEqual(feed_response.status_code, 200)
        self.assertEqual(feed_response.json(), [])

    async def test_attachment_approval_does_not_publish_pending_issue_request(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Attachment-only approval issue",
                description="Attachment approval must not publish this issue by itself.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Guwahati, Assam",
                evidence_note="Two photos are attached for independent review.",
            )
            db.add(issue_request)
            db.flush()
            first_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="road-1.jpg",
                content_type="image/jpeg",
                size_bytes=1024,
                storage_key=f"issue-requests/{issue_request.id}/road-1.jpg",
            )
            second_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="road-2.jpg",
                content_type="image/jpeg",
                size_bytes=1025,
                storage_key=f"issue-requests/{issue_request.id}/road-2.jpg",
            )
            db.add_all([first_attachment, second_attachment])
            db.commit()
            request_id = issue_request.id
            attachment_ids = [first_attachment.id, second_attachment.id]
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        for attachment_id in attachment_ids:
            review_response = await self.client.patch(
                f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/review",
                json={"status": "approved", "review_reason": "Evidence verified."},
                headers={"Authorization": "Bearer moderator"},
            )
            self.assertEqual(review_response.status_code, 200)
            self.assertEqual(review_response.json()["status"], "approved")

        feed_response = await self.client.get("/api/v1/issues")
        detail_response = await self.client.get(
            "/api/v1/issues/attachment-only-approval-issue"
        )
        request_response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(feed_response.status_code, 200)
        self.assertEqual(feed_response.json(), [])
        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(request_response.status_code, 200)
        self.assertEqual(request_response.json()["status"], "submitted")

    async def test_clerk_user_created_webhook_creates_internal_user(self) -> None:
        body, headers = self._signed_clerk_payload(
            {
                "type": "user.created",
                "data": {
                    "id": "user_from_webhook",
                    "first_name": "Webhook",
                    "last_name": "User",
                    "image_url": "https://img.clerk.test/webhook.png",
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
            self.assertEqual(user.avatar_url, "https://img.clerk.test/webhook.png")

    async def test_clerk_user_created_webhook_links_existing_email_user(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            existing_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_old_clerk_id",
                email="from-webhook@example.com",
                display_name="Old Name",
            )
            existing_user_id = existing_user.id
            db.commit()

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
        with session_factory() as db:
            user = UserRepository(db).get_by_clerk_user_id("user_from_webhook")
            self.assertIsNotNone(user)
            assert user is not None
            self.assertEqual(user.id, existing_user_id)
            self.assertEqual(user.email, "from-webhook@example.com")
            self.assertEqual(user.display_name, "Webhook User")

    async def test_current_user_links_existing_email_user_to_clerk_identity(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            existing_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_old_clerk_id",
                email="citizen@example.com",
                display_name="Old Name",
            )
            existing_user_id = existing_user.id
            db.commit()

        response = await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], existing_user_id)
        self.assertEqual(response.json()["clerk_user_id"], "user_123")
        self.assertEqual(response.json()["email"], "citizen@example.com")
        self.assertEqual(response.json()["display_name"], "Crox Citizen")
        self.assertEqual(response.json()["avatar_url"], "https://img.clerk.test/citizen.png")

    async def test_current_user_links_existing_email_user_after_normalization(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            existing_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_old_clerk_id",
                email="  CITIZEN@example.com  ",
                display_name="Old Name",
            )
            existing_user_id = existing_user.id
            db.commit()

        response = await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], existing_user_id)
        self.assertEqual(response.json()["clerk_user_id"], "user_123")
        self.assertEqual(response.json()["email"], "citizen@example.com")
        self.assertEqual(response.json()["display_name"], "Crox Citizen")

    async def test_current_user_links_exact_email_when_normalized_duplicates_exist(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_spaced_clerk_id",
                email="  CITIZEN@example.com  ",
                display_name="Spaced Email User",
            )
            exact_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_exact_clerk_id",
                email="citizen@example.com",
                display_name="Exact Email User",
            )
            exact_user_id = exact_user.id
            db.commit()

        response = await self.client.get(
            "/api/v1/users/me",
            headers={
                "Authorization": "Bearer valid-user",
                "Origin": "http://localhost:3000",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:3000",
        )
        self.assertEqual(response.json()["id"], exact_user_id)
        self.assertEqual(response.json()["clerk_user_id"], "user_123")
        self.assertEqual(response.json()["email"], "citizen@example.com")
        self.assertEqual(response.json()["display_name"], "Crox Citizen")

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

    async def test_clerk_user_deleted_webhook_anonymizes_internal_user(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_delete_webhook",
                email="delete@example.com",
                display_name="Delete Me",
            )
            user.username = "deleted-user"
            db.add(
                IssueRequest(
                    creator_user_id=user.id,
                    title="Referenced user issue",
                    description="This issue keeps a foreign key to the deleted Clerk user.",
                    topic="water",
                    scope="District",
                    location="Hatigaon",
                    evidence_note="",
                )
            )
            db.commit()
            user_id = user.id

        body, headers = self._signed_clerk_payload(
            {"type": "user.deleted", "data": {"id": "user_delete_webhook"}}
        )

        response = await self.client.post(
            "/api/v1/webhooks/clerk", content=body, headers=headers
        )

        self.assertEqual(response.status_code, 202)
        with session_factory() as db:
            user = UserRepository(db).get_by_clerk_user_id("user_delete_webhook")
            self.assertIsNotNone(user)
            assert user is not None
            self.assertEqual(user.id, user_id)
            self.assertIsNone(user.email)
            self.assertIsNone(user.username)
            self.assertIsNone(user.avatar_url)
            self.assertEqual(user.display_name, "Deleted Crox user")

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

    async def test_super_moderator_can_access_moderation_route(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Super Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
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

    async def test_admin_user_list_supports_account_status_filter(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            repository = UserRepository(db)
            repository.create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            suspended_user = repository.create_clerk_user(
                clerk_user_id="user_suspended",
                email="suspended@example.com",
                display_name="Suspended User",
            )
            repository.update_account_restriction(
                suspended_user,
                account_status=AccountStatus.SUSPENDED,
                reason="Repeated unsafe posts.",
                suspended_until=datetime.now(UTC) + timedelta(days=3),
                internal_note="Filter test.",
                restricted_by_user_id=None,
            )
            repository.create_clerk_user(
                clerk_user_id="user_active",
                email="active@example.com",
                display_name="Active User",
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/admin/users",
            params={"account_status": "suspended"},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 1)
        self.assertEqual(len(page["items"]), 1)
        self.assertEqual(page["items"][0]["email"], "suspended@example.com")
        self.assertEqual(page["items"][0]["account_status"], "suspended")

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
        self.assertIn("super_moderator", roles)
        self.assertIn("admin", roles)
        self.assertIn("super_admin", roles)
        self.assertNotIn("issue_request:create", roles["normal_user"]["permissions"])
        self.assertIn("issue_request:create", roles["moderator"]["permissions"])
        self.assertIn("issue_request:create", roles["admin"]["permissions"])
        self.assertIn(
            "issue_request:auto_approve",
            roles["moderator"]["permissions"],
        )
        self.assertIn(
            "issue_request:review_issue_request",
            roles["super_moderator"]["permissions"],
        )
        self.assertNotIn(
            "issue_request:review_issue_request",
            roles["moderator"]["permissions"],
        )
        self.assertIn("admin:manage_roles", roles["admin"]["permissions"])
        self.assertIn("admin:manage_roles", roles["super_admin"]["permissions"])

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

    async def test_admin_invites_and_approves_state_scoped_moderator(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            citizen = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
                platform_role=PlatformRole.NORMAL_USER,
            )
            db.commit()
            citizen_id = citizen.id

        invite_response = await self.client.post(
            "/api/v1/admin/moderator-invitations",
            json={
                "email": "citizen@example.com",
                "state": "Assam",
                "district": None,
                "topics": [],
                "allowed_actions": ["create_issue_requests", "review_issue_requests"],
                "invitation_reason": "Trusted Assam launch moderator.",
                "admin_note": "Invite for controlled launch.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        self.assertEqual(invite_response.status_code, 201)
        invitation = invite_response.json()
        self.assertEqual(invitation["invited_user_id"], citizen_id)

        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(notifications_response.status_code, 200)
        self.assertEqual(
            notifications_response.json()["items"][0]["notification_type"],
            NotificationType.MODERATOR_INVITATION_RECEIVED,
        )
        self.assertEqual(
            notifications_response.json()["items"][0]["href"],
            f"/moderator-invite/{invitation['token']}",
        )

        accept_response = await self.client.post(
            f"/api/v1/moderator-invitations/{invitation['token']}/accept",
            json={
                "full_name": "Crox Citizen",
                "location": "Assam",
                "reason": "I can help review Assam civic issue rooms with local context.",
                "experience": "I have followed local roads and public health issues.",
                "affiliation": "",
                "conflict_of_interest": "I will recuse myself from conflicts.",
                "agrees_evidence_rules": True,
                "agrees_conflict_rules": True,
                "agrees_audit_log": True,
                "agrees_removal": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(accept_response.status_code, 200)
        self.assertEqual(accept_response.json()["status"], "accepted_pending_review")

        approve_response = await self.client.patch(
            f"/api/v1/admin/moderator-invitations/{invitation['id']}/review",
            json={
                "status": "approved",
                "review_reason": "Approved for Assam launch moderation.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        me_response = await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid-user"},
        )
        assam_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Assam launch issue",
                "description": "Moderator can create an issue request inside the assigned Assam scope.",
                "topic": "roads",
                "scope": "District",
                "state": "Assam",
                "district": "Barpeta",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "Evidence exists.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        outside_scope_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Meghalaya launch issue",
                "description": "Moderator should not create outside the assigned Assam scope.",
                "topic": "roads",
                "scope": "District",
                "state": "Meghalaya",
                "district": "Shillong",
                "location": "Shillong, Meghalaya",
                "latitude": 25.5788,
                "longitude": 91.8933,
                "evidence_note": "Evidence exists.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(approve_response.json()["status"], "approved")
        self.assertEqual(me_response.json()["platform_role"], "moderator")
        self.assertEqual(len(me_response.json()["moderator_assignments"]), 1)
        self.assertEqual(me_response.json()["moderator_assignments"][0]["state"], "Assam")
        self.assertEqual(assam_response.status_code, 201)
        self.assertEqual(assam_response.json()["state"], "Assam")
        self.assertEqual(outside_scope_response.status_code, 403)

        with session_factory() as db:
            citizen_notifications = list(
                db.scalars(
                    select(Notification).where(Notification.user_id == citizen_id)
                )
            )
            self.assertIn(
                NotificationType.MODERATOR_INVITATION_REVIEWED,
                {
                    NotificationType(notification.notification_type)
                    for notification in citizen_notifications
                },
            )

    async def test_admin_moderator_invite_requires_existing_crox_user(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.post(
            "/api/v1/admin/moderator-invitations",
            json={
                "email": "not-yet-a-user@example.com",
                "state": "Assam",
                "district": None,
                "topics": [],
                "allowed_actions": ["create_issue_requests"],
                "invitation_reason": "Trusted Assam launch moderator.",
                "admin_note": "Invite after signup.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn("sign up", response.json()["detail"])

    async def test_moderator_invite_requires_at_least_one_allowed_action(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

        response = await self.client.post(
            "/api/v1/admin/moderator-invitations",
            json={
                "email": "citizen@example.com",
                "state": "Assam",
                "district": None,
                "topics": [],
                "allowed_actions": [],
                "invitation_reason": "Trusted Assam launch moderator.",
                "admin_note": "Invite for controlled launch.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_moderator_invite_approval_does_not_downgrade_existing_super_moderator(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            db.commit()

        invite_response = await self.client.post(
            "/api/v1/admin/moderator-invitations",
            json={
                "email": "citizen@example.com",
                "state": "Assam",
                "district": "Barpeta",
                "topics": ["roads"],
                "allowed_actions": ["create_issue_requests"],
                "invitation_reason": "Trusted Barpeta issue creator.",
                "admin_note": "Do not reduce existing role.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        invitation = invite_response.json()
        accept_response = await self.client.post(
            f"/api/v1/moderator-invitations/{invitation['token']}/accept",
            json={
                "full_name": "Crox Citizen",
                "location": "Barpeta",
                "reason": "I can help create scoped civic issue rooms.",
                "experience": "I have followed public road issues locally.",
                "affiliation": "",
                "conflict_of_interest": "I will avoid conflicts.",
                "agrees_evidence_rules": True,
                "agrees_conflict_rules": True,
                "agrees_audit_log": True,
                "agrees_removal": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        approve_response = await self.client.patch(
            f"/api/v1/admin/moderator-invitations/{invitation['id']}/review",
            json={
                "status": "approved",
                "review_reason": "Approved scoped issue creation.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        me_response = await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(invite_response.status_code, 201)
        self.assertEqual(accept_response.status_code, 200)
        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(me_response.json()["platform_role"], "super_moderator")
        self.assertEqual(len(me_response.json()["moderator_assignments"]), 1)
        self.assertEqual(me_response.json()["moderator_assignments"][0]["topics"], ["roads"])

    async def test_scoped_moderator_clear_issue_request_auto_publishes_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Nalbari road shoulder collapse",
                "description": "The road shoulder near Nalbari market has collapsed after rain.",
                "topic": "roads",
                "issue_type": "infrastructure_damage",
                "short_summary": "Road shoulder collapse is creating a safety risk.",
                "urgency_level": "emergency",
                "why_now": "The damaged shoulder is active after rain and may worsen quickly.",
                "public_interest_reason": (
                    "This affects a public market road used by daily commuters "
                    "and requires visible civic response."
                ),
                "affected_groups": ["commuters", "local_businesses"],
                "affected_scope": "Market access road used by daily commuters and local shops.",
                "impact_started_at": "This monsoon",
                "is_recurring": True,
                "responsible_parties": ["Public Works Department"],
                "prior_complaint_reference": "Unknown",
                "official_document_note": "No official document was attached.",
                "desired_outcomes": ["inspection", "repair"],
                "first_public_action": (
                    "Open the public room and request an inspection response from the department."
                ),
                "supporting_links": ["https://example.com/nalbari-road"],
                "scope": "District",
                "state": "Assam",
                "district": "Nalbari",
                "location": "Nalbari, Assam",
                "latitude": 26.4446,
                "longitude": 91.4411,
                "evidence_note": "Local photos and witness notes are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        issues_response = await self.client.get(
            "/api/v1/issues",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "approved")
        self.assertEqual(body["approved_help_types"], [])
        self.assertIsNotNone(body["reviewed_at"])
        self.assertEqual(issues_response.status_code, 200)
        issues = issues_response.json()
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["title"], "Nalbari road shoulder collapse")
        self.assertEqual(issues[0]["source_issue_request_id"], body["id"])
        self.assertEqual(issues[0]["issue_type"], "infrastructure_damage")
        self.assertEqual(issues[0]["urgency_level"], "emergency")
        self.assertEqual(
            issues[0]["short_summary"],
            "Road shoulder collapse is creating a safety risk.",
        )
        self.assertEqual(issues[0]["affected_groups"], ["commuters", "local_businesses"])
        self.assertEqual(
            issues[0]["affected_scope"],
            "Market access road used by daily commuters and local shops.",
        )
        self.assertTrue(issues[0]["is_recurring"])
        self.assertEqual(issues[0]["responsible_parties"], ["Public Works Department"])
        self.assertEqual(issues[0]["desired_outcomes"], ["inspection", "repair"])
        self.assertEqual(issues[0]["supporting_links"], ["https://example.com/nalbari-road"])

    async def test_moderator_can_archive_own_auto_approved_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Nalbari own room archive",
                "description": "The road shoulder near Nalbari market needs immediate review.",
                "topic": "roads",
                "issue_type": "infrastructure_damage",
                "short_summary": "Road shoulder damage is creating a safety risk.",
                "urgency_level": "high",
                "why_now": "The damaged shoulder is active after rain and may worsen quickly.",
                "public_interest_reason": (
                    "This affects a public market road used by daily commuters "
                    "and requires visible civic response."
                ),
                "scope": "District",
                "state": "Assam",
                "district": "Nalbari",
                "location": "Nalbari, Assam",
                "latitude": 26.4446,
                "longitude": 91.4411,
                "evidence_note": "Local photos and witness notes are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        archive_response = await self.client.patch(
            "/api/v1/issues/moderation/nalbari-own-room-archive/status",
            json={
                "status": "archived",
                "reason": "Creator moderator is correcting this issue room.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["status"], "approved")
        self.assertEqual(archive_response.status_code, 200)
        self.assertEqual(archive_response.json()["status"], "archived")

    async def test_moderator_cannot_archive_other_user_issue_room(self) -> None:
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
                Issue(
                    creator_user_id=normal_user.id,
                    slug="other-user-room",
                    title="Other user room",
                    description="Base moderators cannot moderate rooms they did not create.",
                    topic="roads",
                    scope="District",
                    state="Assam",
                    district="Nalbari",
                    location="Nalbari, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()

        response = await self.client.patch(
            "/api/v1/issues/moderation/other-user-room/status",
            json={
                "status": "archived",
                "reason": "Trying to hide another user's room.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json()["detail"],
            "You do not have permission to moderate this issue room.",
        )

    async def test_moderator_auto_approve_is_controlled_by_role_permission(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(
            moderator_id,
            admin_id,
            state="Assam",
            allowed_actions=[ModeratorAction.CREATE_ISSUE_REQUESTS.value],
        )

        update_response = await self.client.put(
            "/api/v1/admin/roles/moderator/permissions",
            json={
                "permissions": [
                    "issue:view",
                    "issue_request:create",
                    "issue_request:view_own",
                ]
            },
            headers={"Authorization": "Bearer admin"},
        )
        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Nalbari road shoulder damage",
                "description": "The road shoulder near Nalbari market has collapsed after rain.",
                "topic": "roads",
                "issue_type": "infrastructure_damage",
                "short_summary": "Road shoulder damage is creating a safety risk.",
                "urgency_level": "high",
                "why_now": "The damaged shoulder is active after rain and may worsen quickly.",
                "public_interest_reason": (
                    "This affects a public market road used by daily commuters "
                    "and requires visible civic response."
                ),
                "scope": "District",
                "state": "Assam",
                "district": "Nalbari",
                "location": "Nalbari, Assam",
                "latitude": 26.4446,
                "longitude": 91.4411,
                "evidence_note": "Local photos and witness notes are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        issues_response = await self.client.get(
            "/api/v1/issues",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "submitted")
        self.assertEqual(issues_response.status_code, 200)
        self.assertEqual(issues_response.json(), [])

    async def test_super_moderator_permissions_are_available_in_role_catalog(self) -> None:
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
        self.assertIn("super_moderator", roles)
        self.assertIn("super_admin", roles)
        self.assertIn(
            "issue_request:auto_approve",
            roles["super_moderator"]["permissions"],
        )
        self.assertIn("admin:manage_roles", roles["super_admin"]["permissions"])

    async def test_scoped_moderator_possible_duplicate_stays_in_review_queue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        first_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Kaziranga eco sensitive zone concern",
                "description": "People are concerned about land changes near Kaziranga wildlife habitat.",
                "topic": "nature",
                "scope": "District",
                "state": "Assam",
                "district": "Golaghat",
                "location": "Kaziranga, Assam",
                "latitude": 26.5775,
                "longitude": 93.1711,
                "evidence_note": "Public documents and local reports are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        duplicate_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Kaziranga land change concern",
                "description": "Residents are concerned about land changes near Kaziranga wildlife habitat.",
                "topic": "nature",
                "scope": "District",
                "state": "Assam",
                "district": "Golaghat",
                "location": "Kaziranga, Assam",
                "latitude": 26.5775,
                "longitude": 93.1711,
                "evidence_note": "Similar public documents are available.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        issues_response = await self.client.get(
            "/api/v1/issues",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(first_response.json()["status"], "approved")
        self.assertEqual(duplicate_response.status_code, 201)
        self.assertEqual(duplicate_response.json()["status"], "submitted")
        self.assertEqual(
            duplicate_response.json()["duplicate_check_status"], "possible_duplicate"
        )
        self.assertEqual(len(issues_response.json()), 1)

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
            "Administrative roles must keep role management permission.",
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

    async def test_admin_can_assign_moderator_role_with_scope_directly(self) -> None:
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
            json={
                "platform_role": "moderator",
                "state": "Assam",
                "district": "Barpeta",
                "topics": ["roads"],
                "allowed_actions": ["create_issue_requests"],
                "reason": "Trusted local room requester.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["platform_role"], "moderator")
        self.assertEqual(len(body["moderator_assignments"]), 1)
        self.assertEqual(body["moderator_assignments"][0]["state"], "Assam")
        self.assertEqual(body["moderator_assignments"][0]["district"], "Barpeta")
        self.assertEqual(body["moderator_assignments"][0]["topics"], ["roads"])
        self.assertEqual(
            body["moderator_assignments"][0]["allowed_actions"],
            ["create_issue_requests"],
        )

        with session_factory() as db:
            notification = db.scalar(
                select(Notification).where(Notification.user_id == target_id)
            )
            self.assertIsNotNone(notification)
            assert notification is not None
            self.assertEqual(
                notification.notification_type,
                "moderator_access_assigned",
            )
            self.assertEqual(notification.href, "/moderation")

    async def test_admin_non_moderator_role_change_removes_active_moderator_scope(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            target = UserRepository(db).create_clerk_user(
                clerk_user_id="user_target",
                email="target@example.com",
                display_name="Target User",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            target_id = target.id
            admin_id = admin.id
            db.commit()
        self._assign_moderator_scope(target_id, admin_id, state="Assam")

        response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/platform-role",
            json={"platform_role": "admin"},
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["platform_role"], "admin")
        self.assertEqual(response.json()["moderator_assignments"], [])

        with session_factory() as db:
            assignment = db.scalar(
                select(ModeratorAssignment).where(
                    ModeratorAssignment.user_id == target_id
                )
            )
            self.assertIsNotNone(assignment)
            assert assignment is not None
            self.assertEqual(assignment.status, ModeratorAssignmentStatus.REMOVED)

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

    async def test_admin_can_suspend_user_with_reason_and_duration(self) -> None:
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
            suspended_until = datetime.now(UTC) + timedelta(days=7)
            db.commit()

        response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/restriction",
            json={
                "account_status": "suspended",
                "reason": "Repeated abusive comments.",
                "suspended_until": suspended_until.isoformat(),
                "internal_note": "Warned before launch.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["account_status"], "suspended")
        self.assertEqual(body["restriction_reason"], "Repeated abusive comments.")
        self.assertIsNotNone(body["suspended_until"])
        self.assertIsNotNone(body["restricted_at"])

        with session_factory() as db:
            target = db.get(User, target_id)
            event = db.scalar(
                select(AuditLog).where(AuditLog.event_type == "user.suspended")
            )
            notification = db.scalar(
                select(Notification).where(Notification.user_id == target_id)
            )
            self.assertIsNotNone(target)
            assert target is not None
            self.assertEqual(target.account_status, AccountStatus.SUSPENDED)
            self.assertIsNotNone(event)
            assert event is not None
            self.assertEqual(event.target_user_id, target_id)
            self.assertEqual(event.metadata_json["reason"], "Repeated abusive comments.")
            self.assertIsNotNone(notification)
            assert notification is not None
            self.assertEqual(notification.notification_type, "user_suspended")

    async def test_admin_can_ban_and_restore_user(self) -> None:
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

        ban_response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/restriction",
            json={
                "account_status": "banned",
                "reason": "Posted private citizen information.",
                "internal_note": "Launch-day safety action.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        restore_response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/restriction",
            json={
                "account_status": "active",
                "reason": "Restriction reviewed and lifted.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(ban_response.status_code, 200)
        self.assertEqual(ban_response.json()["account_status"], "banned")
        self.assertEqual(restore_response.status_code, 200)
        self.assertEqual(restore_response.json()["account_status"], "active")
        self.assertIsNone(restore_response.json()["restriction_reason"])

        with session_factory() as db:
            events = list(
                db.scalars(
                    select(AuditLog)
                    .where(AuditLog.target_user_id == target_id)
                    .order_by(AuditLog.created_at)
                )
            )
            self.assertEqual(
                [event.event_type for event in events],
                ["user.banned", "user.restored"],
            )

    async def test_admin_can_view_user_restriction_history(self) -> None:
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
            suspended_until = datetime.now(UTC) + timedelta(days=2)
            db.commit()

        suspend_response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/restriction",
            json={
                "account_status": "suspended",
                "reason": "Repeated abusive comments.",
                "suspended_until": suspended_until.isoformat(),
                "internal_note": "Appeal allowed after 48 hours.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        restore_response = await self.client.patch(
            f"/api/v1/admin/users/{target_id}/restriction",
            json={
                "account_status": "active",
                "reason": "Appeal reviewed and accepted.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(suspend_response.status_code, 200)
        self.assertEqual(restore_response.status_code, 200)

        response = await self.client.get(
            f"/api/v1/admin/users/{target_id}/restriction-history",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        history = response.json()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["event_type"], "user.restored")
        self.assertEqual(history[0]["actor_email"], "admin@example.com")
        self.assertEqual(history[0]["reason"], "Appeal reviewed and accepted.")
        self.assertIsNone(history[0]["internal_note"])
        self.assertEqual(history[1]["event_type"], "user.suspended")
        self.assertEqual(history[1]["actor_display_name"], "Crox Admin")
        self.assertEqual(history[1]["reason"], "Repeated abusive comments.")
        self.assertEqual(history[1]["internal_note"], "Appeal allowed after 48 hours.")
        self.assertIsNotNone(history[1]["suspended_until"])

    async def test_admin_cannot_restrict_self(self) -> None:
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
            f"/api/v1/admin/users/{admin_id}/restriction",
            json={
                "account_status": "suspended",
                "reason": "Self restriction should not be allowed.",
                "suspended_until": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_suspended_user_cannot_create_issue_request_comment_or_video_update(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            normal_user.account_status = AccountStatus.SUSPENDED
            normal_user.suspended_until = datetime.now(UTC) + timedelta(days=1)
            normal_user.restriction_reason = "Repeated unsafe posts."
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="restricted-user-room",
                    title="Restricted user room",
                    description="Approved issue room.",
                    topic="roads",
                    scope="District",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()

        issue_request_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Suspended request",
                "description": "This should not be accepted.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "Evidence exists.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        comment_response = await self.client.post(
            "/api/v1/issues/restricted-user-room/comments",
            json={"body": "This should be blocked."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "restricted-comment-1",
            },
        )
        video_response = await self.client.post(
            "/api/v1/issues/restricted-user-room/video-updates/upload-url",
            json={
                "file_name": "blocked.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(issue_request_response.status_code, 403)
        self.assertEqual(comment_response.status_code, 403)
        self.assertEqual(video_response.status_code, 403)
        self.assertIn("suspended", comment_response.json()["detail"].lower())

    async def test_expired_suspension_does_not_bypass_launch_create_policy(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            normal_user.account_status = AccountStatus.SUSPENDED
            normal_user.suspended_until = datetime.now(UTC) - timedelta(minutes=5)
            normal_user.restriction_reason = "Expired suspension."
            db.commit()

        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Allowed after suspension",
                "description": "Expired suspension should not block this issue request from being submitted.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "Evidence exists.",
            },
            headers={"Authorization": "Bearer valid-user"},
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

    async def test_admin_can_create_and_list_own_issue_requests(self) -> None:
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
            headers={"Authorization": "Bearer bootstrap-admin"},
        )
        mine_response = await self.client.get(
            "/api/v1/issue-requests/mine",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(create_response.status_code, 201)
        created = create_response.json()
        self.assertEqual(created["title"], "Scholarship payments delayed")
        self.assertEqual(created["status"], "approved")
        self.assertEqual(created["latitude"], 26.322)
        self.assertEqual(created["longitude"], 91.0063)
        self.assertEqual(mine_response.status_code, 200)
        self.assertEqual(len(mine_response.json()), 1)
        self.assertEqual(mine_response.json()[0]["id"], created["id"])

    async def test_india_wide_issue_request_does_not_require_location_fields(self) -> None:
        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "UPI MDR policy discussion",
                "description": (
                    "Citizens need a national room to understand who pays UPI MDR "
                    "costs and how the policy affects merchants and consumers."
                ),
                "topic": "governance",
                "room_type": "policy",
                "room_intent": "policy_understanding",
                "short_summary": "A national discussion on UPI MDR policy impact.",
                "urgency_level": "medium",
                "why_now": "The payment policy debate is active and needs source-led public context.",
                "public_interest_reason": (
                    "The policy can affect small merchants, customers, banks, "
                    "and digital payment adoption across India."
                ),
                "scope": "India-wide",
                "evidence_note": "Official circulars can be attached during review.",
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(create_response.status_code, 201)
        body = create_response.json()
        self.assertEqual(body["scope"], "India-wide")
        self.assertIsNone(body["state"])
        self.assertIsNone(body["district"])
        self.assertEqual(body["location"], "India-wide")
        self.assertIsNone(body["latitude"])
        self.assertIsNone(body["longitude"])

    async def test_district_issue_request_requires_state_and_district(self) -> None:
        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "District scholarship delay",
                "description": "Students need a district room for delayed scholarship payments.",
                "topic": "education",
                "scope": "District",
                "location": "Scholarship office",
                "evidence_note": "College notices are available.",
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(create_response.status_code, 422)

    async def test_locality_issue_request_requires_place_name(self) -> None:
        create_response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Broken drain near school",
                "description": "Students need a locality room because the drain blocks school access.",
                "topic": "water",
                "scope": "Locality",
                "state": "Assam",
                "district": "Barpeta",
                "evidence_note": "Photos can be added.",
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(create_response.status_code, 422)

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
            headers={"Authorization": "Bearer bootstrap-admin"},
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
            headers={"Authorization": "Bearer bootstrap-admin"},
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
            headers={"Authorization": "Bearer bootstrap-admin"},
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
            headers={"Authorization": "Bearer bootstrap-admin"},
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
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    async def test_normal_user_cannot_access_issue_request_review_queue(self) -> None:
        response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_creator_can_fetch_own_issue_request_detail(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Owner visible request",
                description="The creator should be able to inspect all submitted facts.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                latitude=12.9716,
                longitude=77.5946,
                evidence_note="Residents shared field notes.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["id"], request_id)
        self.assertEqual(body["title"], "Owner visible request")
        self.assertEqual(body["evidence_note"], "Residents shared field notes.")

    async def test_creator_can_update_submitted_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Original issue request",
                description="The creator should be able to improve submitted facts.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                latitude=12.9716,
                longitude=77.5946,
                evidence_note="Original field note.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}",
            json={
                "title": "Updated issue request",
                "description": "The creator added better location, evidence, and impact details.",
                "topic": "sanitation",
                "scope": "District",
                "location": "Guwahati, Assam",
                "latitude": 26.1445,
                "longitude": 91.7362,
                "evidence_note": "Updated photos and ward complaint link.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["title"], "Updated issue request")
        self.assertEqual(body["topic"], "sanitation")
        self.assertEqual(body["status"], "submitted")
        self.assertIsNone(body["pending_update_created_at"])

    async def test_other_user_cannot_update_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Owner only request",
                description="Other users must not be allowed to rewrite this request.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}",
            json={
                "title": "Malicious update",
                "description": "This edit should not be accepted from a different user.",
                "topic": "governance",
                "scope": "State",
                "location": "Assam",
                "latitude": 26.2,
                "longitude": 91.7,
                "evidence_note": "No permission.",
            },
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_moderator_can_fetch_issue_request_detail(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Moderator visible request",
                description="Moderators should inspect submitted queue details.",
                topic="health",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                latitude=26.3219,
                longitude=91.0052,
                evidence_note="Hospital staff reported missing night coverage.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["id"], request_id)
        self.assertEqual(body["title"], "Moderator visible request")

    async def test_moderator_cannot_fetch_issue_request_detail_outside_scope(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Out of scope request detail",
                description="Direct request detail must respect review scope.",
                topic="health",
                scope="District",
                state="Meghalaya",
                district="Shillong",
                location="Shillong, Meghalaya",
                evidence_note="Sensitive evidence metadata lives behind this request.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer moderator"},
        )
        admin_response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(admin_response.status_code, 200)

    async def test_creator_can_upload_and_list_issue_request_attachment(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Attachment request",
                description="The creator should be able to attach evidence files.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
            json={
                "file_name": "water-report.pdf",
                "content_type": "application/pdf",
                "size_bytes": 2048,
                "attachment_type": "document",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(upload_response.status_code, 200)
        upload_body = upload_response.json()
        self.assertEqual(upload_body["method"], "PUT")
        self.assertEqual(upload_body["headers"]["Content-Type"], "application/pdf")
        self.assertIn(f"issue-requests/{request_id}/", upload_body["storage_key"])

        create_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments",
            json={
                "attachment_type": "other",
                "file_name": "water-report.pdf",
                "content_type": "application/pdf",
                "size_bytes": 2048,
                "storage_key": upload_body["storage_key"],
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        list_response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}/attachments",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(
            create_response.json()["allowed_actions"],
            [
                "evidence.view",
                "evidence.edit_unapproved",
                "evidence.delete_unapproved",
            ],
        )
        attachments = list_response.json()
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0]["file_name"], "water-report.pdf")
        self.assertEqual(attachments[0]["attachment_type"], "document")
        self.assertEqual(attachments[0]["evidence_type"], "other")
        self.assertEqual(attachments[0]["status"], "pending_review")
        self.assertEqual(attachments[0]["visibility"], "private")
        self.assertEqual(
            attachments[0]["allowed_actions"],
            [
                "evidence.view",
                "evidence.edit_unapproved",
                "evidence.delete_unapproved",
            ],
        )
        self.assertNotIn("storage_key", create_response.json())
        self.assertNotIn("storage_key", attachments[0])
        self.assertNotIn("internal_reason", attachments[0])
        self.assertNotIn("reviewed_by_user_id", attachments[0])

    async def test_direct_video_upload_metadata_is_classified_from_content_type(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Video attachment request",
                description="The creator should be able to attach video evidence.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
            json={
                "file_name": "waterlogging.mp4",
                "content_type": "video/mp4",
                "size_bytes": 4096,
                "attachment_type": "other",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(upload_response.status_code, 200)
        self.assertEqual(upload_response.json()["headers"]["Content-Type"], "video/mp4")

        create_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments",
            json={
                "attachment_type": "other",
                "file_name": "waterlogging.mp4",
                "content_type": "video/mp4",
                "size_bytes": 4096,
                "storage_key": upload_response.json()["storage_key"],
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["attachment_type"], "video")

    async def test_disabled_evidence_policy_blocks_request_attachment_upload(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Evidence locked request",
                description="Evidence should be blocked when room policy disables it.",
                topic="water",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                evidence_policy=IssueEvidencePolicy.DISABLED,
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
            json={
                "file_name": "blocked.pdf",
                "content_type": "application/pdf",
                "size_bytes": 2048,
                "attachment_type": "document",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn("Evidence uploads are disabled", response.json()["detail"])

    async def test_creator_can_upload_attachment_file_through_api(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="File upload request",
                description="The API should upload file bytes to object storage.",
                topic="water",
                scope="Locality",
                location="Bengaluru, Karnataka",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload",
            params={"file_name": "field-photo.jpg"},
            content=b"fake-image-bytes",
            headers={
                "Authorization": "Bearer valid-user",
                "Content-Type": "image/jpeg",
            },
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["file_name"], "field-photo.jpg")
        self.assertEqual(body["attachment_type"], "image")
        self.assertEqual(body["size_bytes"], len(b"fake-image-bytes"))
        self.assertNotIn("storage_key", body)
        self.assertNotIn("internal_reason", body)
        self.assertNotIn("reviewed_by_user_id", body)

        with session_factory() as db:
            attachment = db.get(IssueRequestAttachment, body["id"])
            assert attachment is not None
            self.assertEqual(
                self.app.state.storage_signer.uploaded_objects[attachment.storage_key],
                b"fake-image-bytes",
            )

    async def test_other_normal_user_cannot_attach_to_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Private attachment request",
                description="Other normal users should not add files.",
                topic="education",
                scope="District",
                location="Bengaluru, Karnataka",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
            json={
                "file_name": "other.pdf",
                "content_type": "application/pdf",
                "size_bytes": 100,
                "attachment_type": "document",
            },
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_moderator_can_get_attachment_download_url(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Moderator attachment request",
                description="Moderators should inspect evidence attachments.",
                topic="health",
                scope="District",
                state="Karnataka",
                district="Bengaluru",
                location="Bengaluru, Karnataka",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(
            moderator_id,
            admin_id,
            state="Karnataka",
            district="Bengaluru",
        )

        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
            json={
                "file_name": "clinic-photo.jpg",
                "content_type": "image/jpeg",
                "size_bytes": 4096,
                "attachment_type": "image",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        create_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments",
            json={
                "attachment_type": "image",
                "file_name": "clinic-photo.jpg",
                "content_type": "image/jpeg",
                "size_bytes": 4096,
                "storage_key": upload_response.json()["storage_key"],
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        attachment_id = create_response.json()["id"]

        download_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/download-url",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(download_response.status_code, 200)
        self.assertTrue(download_response.json()["download_url"].startswith("https://download.test/"))

    async def test_scoped_reviewer_attachment_list_requires_request_scope(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            requests = [
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Scoped evidence list",
                    description="This request is inside the moderator assignment.",
                    topic="roads",
                    scope="District",
                    state="Assam",
                    district="Barpeta",
                    location="Barpeta, Assam",
                    evidence_note="",
                ),
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Wrong state evidence list",
                    description="This request is outside the moderator state.",
                    topic="roads",
                    scope="District",
                    state="Meghalaya",
                    district="Barpeta",
                    location="Barpeta, Meghalaya",
                    evidence_note="",
                ),
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Wrong district evidence list",
                    description="This request is outside the moderator district.",
                    topic="roads",
                    scope="District",
                    state="Assam",
                    district="Guwahati",
                    location="Guwahati, Assam",
                    evidence_note="",
                ),
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Wrong topic evidence list",
                    description="This request is outside the moderator topic.",
                    topic="water",
                    scope="District",
                    state="Assam",
                    district="Barpeta",
                    location="Barpeta, Assam",
                    evidence_note="",
                ),
            ]
            db.add_all(requests)
            db.flush()
            for issue_request in requests:
                db.add(
                    IssueRequestAttachment(
                        issue_request_id=issue_request.id,
                        uploader_user_id=normal_user.id,
                        attachment_type=IssueRequestAttachmentType.IMAGE,
                        file_name=f"{issue_request.id}.jpg",
                        content_type="image/jpeg",
                        size_bytes=1024,
                        storage_key=f"issue-requests/{issue_request.id}/evidence.jpg",
                    )
                )
            db.commit()
            in_scope_request_id = requests[0].id
            wrong_scope_request_ids = [request.id for request in requests[1:]]
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(
            moderator_id,
            admin_id,
            state="Assam",
            district="Barpeta",
            topics=["roads"],
        )

        allowed_response = await self.client.get(
            f"/api/v1/issue-requests/{in_scope_request_id}/attachments",
            headers={"Authorization": "Bearer moderator"},
        )
        denied_responses = [
            await self.client.get(
                f"/api/v1/issue-requests/{request_id}/attachments",
                headers={"Authorization": "Bearer moderator"},
            )
            for request_id in wrong_scope_request_ids
        ]
        admin_response = await self.client.get(
            f"/api/v1/issue-requests/{wrong_scope_request_ids[0]}/attachments",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(allowed_response.status_code, 200)
        self.assertEqual(len(allowed_response.json()), 1)
        self.assertEqual(
            allowed_response.json()[0]["allowed_actions"],
            [
                "evidence.view",
                "evidence.review",
                "evidence.approve",
                "evidence.reject",
                "evidence.hide",
            ],
        )
        self.assertEqual([response.status_code for response in denied_responses], [403, 403, 403])
        self.assertEqual(admin_response.status_code, 200)

    async def test_scoped_super_moderator_approved_evidence_actions_do_not_offer_removal_request(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approved evidence actions",
                description="Moderator should not get requester-only removal actions.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.flush()
            db.add(
                IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=normal_user.id,
                    attachment_type=IssueRequestAttachmentType.IMAGE,
                    file_name="approved.jpg",
                    content_type="image/jpeg",
                    size_bytes=1024,
                    storage_key=f"issue-requests/{issue_request.id}/approved.jpg",
                    status=IssueRequestAttachmentStatus.APPROVED,
                    visibility=IssueRequestAttachmentVisibility.PUBLIC,
                )
            )
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(
            moderator_id,
            admin_id,
            state="Assam",
            district="Barpeta",
            topics=["roads"],
        )

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}/attachments",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()[0]["allowed_actions"],
            [
                "evidence.view",
                "evidence.hide",
            ],
        )

    async def test_plain_moderator_cannot_list_attachment_metadata_via_scope_only(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Super moderator scoped evidence list",
                description="Super moderators still need assignment scope.",
                topic="roads",
                scope="District",
                state="Meghalaya",
                district="Shillong",
                location="Shillong, Meghalaya",
                evidence_note="",
            )
            db.add(issue_request)
            db.flush()
            db.add(
                IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=normal_user.id,
                    attachment_type=IssueRequestAttachmentType.IMAGE,
                    file_name="super-scope.jpg",
                    content_type="image/jpeg",
                    size_bytes=1024,
                    storage_key=f"issue-requests/{issue_request.id}/super-scope.jpg",
                )
            )
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Meghalaya")

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}/attachments",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_other_normal_user_cannot_fetch_issue_request_detail(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Private request detail",
                description="Other normal users should not inspect this request.",
                topic="education",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer other-user"},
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
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Queue request",
                    description="Moderators should be able to review this.",
                    topic="health",
                    scope="District",
                    state="Assam",
                    district="Barpeta",
                    location="Barpeta, Assam",
                    evidence_note="",
                )
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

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
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Possible duplicate water issue",
                    description="Families reported a similar water complaint.",
                    topic="water",
                    scope="Locality",
                    state="Karnataka",
                    district="Bengaluru",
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
                    state="Assam",
                    district="Guwahati",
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
                    state="Assam",
                    district="Barpeta",
                    location="Barpeta, Assam",
                    evidence_note="",
                    duplicate_check_status="clear",
                )
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._assign_moderator_scope(moderator_id, admin_id, state="Karnataka")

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

    async def test_scoped_moderator_review_queue_only_shows_assigned_state(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            assam_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Assam queue request",
                description="This should be visible to the Assam moderator.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            meghalaya_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Meghalaya queue request",
                description="This should not be visible to the Assam moderator.",
                topic="roads",
                scope="District",
                state="Meghalaya",
                district="Shillong",
                location="Shillong, Meghalaya",
                evidence_note="",
            )
            db.add_all([assam_request, meghalaya_request])
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 1)
        self.assertEqual(page["items"][0]["title"], "Assam queue request")

    async def test_unassigned_moderator_review_queue_is_empty(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                IssueRequest(
                    creator_user_id=normal_user.id,
                    title="Unassigned moderator hidden request",
                    description="A moderator without assignment should not see this.",
                    topic="roads",
                    scope="District",
                    state="Assam",
                    district="Barpeta",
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
        self.assertEqual(response.json()["total"], 0)

    async def test_scoped_moderator_cannot_review_outside_assigned_state(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Shillong water issue",
                description="This issue is outside the moderator assignment.",
                topic="water",
                scope="District",
                state="Meghalaya",
                district="Shillong",
                location="Shillong, Meghalaya",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "rejected",
                "review_reason": "Outside my assigned review scope.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json()["detail"],
            "You can only review room requests inside your moderator assignment.",
        )

    async def test_moderator_cannot_review_request_without_state_scope(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Missing scope request",
                description="This request cannot be assigned to a moderator scope.",
                topic="roads",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "rejected",
                "review_reason": "Missing scope.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json()["detail"],
            "This room request is missing state scope for moderator review.",
        )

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
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Needs assignment",
                description="This request needs a clear queue owner.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            reviewer_id = reviewer.id
            admin_id = admin.id
        self._assign_moderator_scope(reviewer_id, admin_id, state="Assam")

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
                platform_role=PlatformRole.SUPER_MODERATOR,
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
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            assigned_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Assigned to current reviewer",
                description="This request should appear in my assigned queue.",
                topic="water",
                scope="Locality",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
                assigned_reviewer_user_id=reviewer.id,
            )
            unassigned_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Unassigned request",
                description="This request should appear only in unassigned queue.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Guwahati, Assam",
                evidence_note="",
            )
            db.add_all([assigned_request, unassigned_request])
            db.commit()
            reviewer_id = reviewer.id
            admin_id = admin.id
        self._assign_moderator_scope(reviewer_id, admin_id, state="Assam")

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
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Audit assignment",
                description="Assignment changes must be auditable.",
                topic="health",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            reviewer_id = reviewer.id
            admin_id = admin.id
        self._assign_moderator_scope(reviewer_id, admin_id, state="Assam")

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
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Needs rejection",
                description="This request lacks enough public evidence.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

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

    async def test_owner_can_tombstone_unapproved_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Delete my submitted issue",
                description="The requester should be able to remove this before approval.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="delete-me.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/delete-me.jpg",
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            normal_user_id = normal_user.id

        delete_response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )
        get_response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(delete_response.status_code, 204)
        self.assertEqual(get_response.status_code, 404)
        with session_factory() as db:
            issue_request_after = db.get(IssueRequest, request_id)
            attachments = list(
                db.scalars(
                    select(IssueRequestAttachment).where(
                        IssueRequestAttachment.issue_request_id == request_id
                    )
                )
            )
            audit_events = list(
                db.scalars(
                    select(AuditLog).where(
                        AuditLog.event_type == "issue_request.tombstoned"
                    )
                )
            )
            audit_events = [
                event
                for event in audit_events
                if event.metadata_json.get("issue_request_id") == request_id
            ]
            self.assertIsNotNone(issue_request_after)
            assert issue_request_after is not None
            self.assertEqual(
                issue_request_after.retention_status,
                IssueRequestRetentionStatus.TOMBSTONED,
            )
            self.assertIsNotNone(issue_request_after.tombstoned_at)
            self.assertEqual(issue_request_after.tombstoned_by_user_id, normal_user_id)
            self.assertEqual(
                issue_request_after.tombstone_reason,
                IssueRequestTombstoneReason.REQUESTER_DELETED,
            )
            self.assertEqual([attachment.id for attachment in attachments], [attachment_id])
            self.assertEqual(len(audit_events), 1)
            self.assertEqual(
                audit_events[0].metadata_json["tombstone_reason"],
                "requester_deleted",
            )

    async def test_other_user_cannot_delete_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Protected submitted issue",
                description="Another user cannot delete this request.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_admin_can_tombstone_another_users_unapproved_issue_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Admin deleted submitted issue",
                description="Admins can remove non-public submitted requests.",
                topic="roads",
                scope="District",
                location="Jorabat, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id

        response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 204)
        with session_factory() as db:
            issue_request_after = db.get(IssueRequest, request_id)
            assert issue_request_after is not None
            self.assertEqual(
                issue_request_after.retention_status,
                IssueRequestRetentionStatus.TOMBSTONED,
            )
            self.assertEqual(
                issue_request_after.tombstone_reason,
                IssueRequestTombstoneReason.ADMIN_REMOVED,
            )

    async def test_rejected_and_duplicate_redirected_requests_can_be_tombstoned(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            rejected_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Rejected request tombstone",
                description="Rejected requests can be removed from normal views.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
                status=IssueRequestStatus.REJECTED,
            )
            duplicate_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Duplicate request tombstone",
                description="Duplicate redirected requests can be removed from normal views.",
                topic="roads",
                scope="District",
                location="Barpeta, Assam",
                evidence_note="",
                status=IssueRequestStatus.DUPLICATE_REDIRECTED,
            )
            db.add_all([rejected_request, duplicate_request])
            db.commit()
            request_ids = [rejected_request.id, duplicate_request.id]

        for request_id in request_ids:
            response = await self.client.delete(
                f"/api/v1/issue-requests/{request_id}",
                headers={"Authorization": "Bearer valid-user"},
            )
            self.assertEqual(response.status_code, 204)

        with session_factory() as db:
            tombstoned = [
                db.get(IssueRequest, request_id).retention_status
                for request_id in request_ids
            ]
        self.assertEqual(
            tombstoned,
            [
                IssueRequestRetentionStatus.TOMBSTONED,
                IssueRequestRetentionStatus.TOMBSTONED,
            ],
        )

    async def test_tombstoned_request_blocks_normal_request_and_attachment_operations(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Tombstoned request blocks operations",
                description="Normal request-owned operations should no longer work.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.flush()
            pending_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="pending.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/pending.jpg",
            )
            rejected_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.DOCUMENT,
                file_name="rejected.pdf",
                content_type="application/pdf",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/rejected.pdf",
                status=IssueRequestAttachmentStatus.REJECTED,
                visibility=IssueRequestAttachmentVisibility.PRIVATE,
            )
            approved_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approved.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/approved.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add_all([pending_attachment, rejected_attachment, approved_attachment])
            db.commit()
            request_id = issue_request.id
            pending_attachment_id = pending_attachment.id
            rejected_attachment_id = rejected_attachment.id
            approved_attachment_id = approved_attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(
            moderator_id,
            admin_id,
            state="Assam",
            district="Barpeta",
        )
        delete_response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(delete_response.status_code, 204)

        cases = [
            self.client.get(
                f"/api/v1/issue-requests/{request_id}",
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.patch(
                f"/api/v1/issue-requests/{request_id}",
                json={
                    "title": "Updated tombstoned request",
                    "description": "This must not update.",
                    "topic": "roads",
                    "room_type": "issue",
                    "room_intent": "action_needed",
                    "scope": "District",
                    "state": "Assam",
                    "district": "Barpeta",
                    "location": "Barpeta, Assam",
                    "evidence_note": "",
                },
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.get(
                f"/api/v1/issue-requests/{request_id}/attachments",
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.post(
                f"/api/v1/issue-requests/{request_id}/attachments/upload-url",
                json={
                    "file_name": "blocked.jpg",
                    "content_type": "image/jpeg",
                    "size_bytes": 1024,
                },
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.post(
                f"/api/v1/issue-requests/{request_id}/attachments",
                json={
                    "file_name": "blocked.jpg",
                    "content_type": "image/jpeg",
                    "size_bytes": 1024,
                    "storage_key": f"issue-requests/{request_id}/blocked.jpg",
                },
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.patch(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{pending_attachment_id}"
                ),
                json={"evidence_type": "photo"},
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.delete(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{pending_attachment_id}"
                ),
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.post(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{rejected_attachment_id}/replacement"
                ),
                json={
                    "file_name": "replacement.pdf",
                    "content_type": "application/pdf",
                    "size_bytes": 1024,
                    "storage_key": f"issue-requests/{request_id}/replacement.pdf",
                },
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.post(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{approved_attachment_id}/request-removal"
                ),
                json={
                    "reason_code": "user_requested_removal",
                    "public_reason": "I uploaded the wrong file.",
                },
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.patch(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{pending_attachment_id}/review"
                ),
                json={"status": "approved"},
                headers={"Authorization": "Bearer moderator"},
            ),
            self.client.post(
                (
                    f"/api/v1/issue-requests/{request_id}/attachments/"
                    f"{approved_attachment_id}/download-url"
                ),
                headers={"Authorization": "Bearer valid-user"},
            ),
            self.client.patch(
                f"/api/v1/issue-requests/{request_id}/assignment",
                json={"assigned_reviewer_user_id": moderator_id},
                headers={"Authorization": "Bearer moderator"},
            ),
            self.client.patch(
                f"/api/v1/issue-requests/{request_id}/review",
                json={"status": "approved", "review_reason": "Ready."},
                headers={"Authorization": "Bearer moderator"},
            ),
        ]

        responses = [await case for case in cases]

        self.assertTrue(
            all(response.status_code in {404, 409} for response in responses)
        )

    async def test_tombstoned_request_is_excluded_from_request_lists(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Hidden tombstoned request",
                description="Tombstoned requests should disappear from active lists.",
                topic="roads",
                scope="State",
                state="Assam",
                location="Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        delete_response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )
        requester_list_response = await self.client.get(
            "/api/v1/issue-requests/mine",
            headers={"Authorization": "Bearer valid-user"},
        )
        queue_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(delete_response.status_code, 204)
        self.assertNotIn(
            request_id,
            {item["id"] for item in requester_list_response.json()},
        )
        self.assertNotIn(
            request_id,
            {item["id"] for item in queue_response.json()["items"]},
        )

    async def test_tombstone_rolls_back_if_audit_event_fails(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Rollback tombstone request",
                description="Tombstone and audit event should commit together.",
                topic="roads",
                scope="State",
                state="Assam",
                location="Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="rollback.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/rollback.jpg",
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id

        with patch(
            "crox.issue_requests.service.AuditLogRepository.record",
            side_effect=RuntimeError("audit write failed"),
        ):
            with self.assertRaises(RuntimeError):
                await self.client.delete(
                    f"/api/v1/issue-requests/{request_id}",
                    headers={"Authorization": "Bearer valid-user"},
                )

        with session_factory() as db:
            issue_request_after = db.get(IssueRequest, request_id)
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            audit_events = list(
                db.scalars(
                    select(AuditLog).where(
                        AuditLog.event_type == "issue_request.tombstoned"
                    )
                )
            )

        assert issue_request_after is not None
        self.assertEqual(
            issue_request_after.retention_status,
            IssueRequestRetentionStatus.ACTIVE,
        )
        self.assertIsNotNone(attachment_after)
        self.assertEqual(audit_events, [])

    async def test_approved_public_issue_request_cannot_be_deleted_from_request_flow(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Public issue cannot disappear from request delete",
                description="Public rooms need a separate archive workflow.",
                topic="roads",
                scope="District",
                location="Jorabat, Assam",
                evidence_note="",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            issue = Issue(
                source_issue_request_id=issue_request.id,
                creator_user_id=normal_user.id,
                slug="public-issue-cannot-disappear-from-request-delete",
                title=issue_request.title,
                description=issue_request.description,
                topic=issue_request.topic,
                scope=issue_request.scope,
                location=issue_request.location,
                evidence_note="",
            )
            db.add(issue)
            db.commit()
            request_id = issue_request.id

        response = await self.client.delete(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 409)

    async def test_moderator_approval_publishes_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Scholarship payments delayed",
                description="Students in Barpeta have not received payments for six months.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                latitude=26.322,
                longitude=91.0063,
                evidence_note="College notice and bank screenshots are available.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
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

    async def test_moderator_approval_publishes_only_approved_help_types(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Help requested road issue",
                description="Residents want support from legal, media, and local experts.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Two road photos and complaint details.",
                requested_help_types=[
                    "legal_help",
                    "media_coverage",
                    "subject_expert",
                ],
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "approved",
                "review_reason": "Legal and expert review are useful first.",
                "approved_help_types": ["legal_help", "subject_expert"],
            },
            headers={"Authorization": "Bearer moderator"},
        )
        public_response = await self.client.get("/api/v1/issues/help-requested-road-issue")

        self.assertEqual(review_response.status_code, 200)
        self.assertEqual(
            review_response.json()["requested_help_types"],
            ["legal_help", "media_coverage", "subject_expert"],
        )
        self.assertEqual(
            review_response.json()["approved_help_types"],
            ["legal_help", "subject_expert"],
        )
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(
            public_response.json()["approved_help_types"],
            ["legal_help", "subject_expert"],
        )

    async def test_moderator_redirects_duplicate_request_to_existing_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            existing_issue = Issue(
                creator_user_id=normal_user.id,
                approved_by_user_id=moderator.id,
                slug="kaziranga-land-issue",
                title="Kaziranga land issue",
                description="People are already discussing the Kaziranga land issue in one room.",
                topic="nature",
                scope="District",
                state="Assam",
                district="Golaghat",
                location="Kaziranga, Assam",
                latitude=26.5775,
                longitude=93.1711,
                evidence_note="Existing public room with evidence.",
                status=IssueStatus.OPEN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Kaziranga land concern",
                description="Another report about the same Kaziranga land issue should not split attention.",
                topic="nature",
                scope="District",
                state="Assam",
                district="Golaghat",
                location="Kaziranga, Assam",
                latitude=26.5775,
                longitude=93.1711,
                evidence_note="I saw the same issue locally.",
            )
            db.add_all([existing_issue, issue_request])
            db.commit()
            request_id = issue_request.id
            issue_id = existing_issue.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "duplicate_redirected",
                "review_reason": "A public room already covers this issue. Please contribute there.",
                "duplicate_of_issue_id": issue_id,
            },
            headers={"Authorization": "Bearer moderator"},
        )
        issues_response = await self.client.get(
            "/api/v1/issues", headers={"Authorization": "Bearer valid-user"}
        )

        self.assertEqual(review_response.status_code, 200)
        reviewed = review_response.json()
        self.assertEqual(reviewed["status"], "duplicate_redirected")
        self.assertEqual(reviewed["duplicate_of_issue_id"], issue_id)
        self.assertIsNotNone(reviewed["duplicate_redirected_at"])
        self.assertEqual(reviewed["review_reason"], "A public room already covers this issue. Please contribute there.")
        self.assertEqual(issues_response.status_code, 200)
        self.assertEqual(len(issues_response.json()), 1)
        self.assertEqual(issues_response.json()[0]["slug"], "kaziranga-land-issue")

    async def test_duplicate_redirect_requires_existing_public_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Missing road drain duplicate",
                description="This request should only redirect to a real public issue room.",
                topic="roads",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Guwahati, Assam",
                evidence_note="Local report.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "duplicate_redirected",
                "review_reason": "Existing room should be selected.",
                "duplicate_of_issue_id": "missing-issue-id",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(review_response.status_code, 404)
        self.assertEqual(review_response.json()["detail"], "Duplicate issue room not found.")

    async def test_user_help_offer_becomes_visible_assignment_after_review(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Help slot road issue",
                description="Residents need a lawyer and a reporter to move this forward.",
                topic="roads",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Two photos and a resident statement.",
                requested_help_types=["legal_help", "media_coverage"],
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "approved",
                "review_reason": "Needs verified help.",
                "approved_help_types": ["legal_help"],
            },
            headers={"Authorization": "Bearer moderator"},
        )
        self.assertEqual(review_response.status_code, 200)

        unsupported_response = await self.client.post(
            "/api/v1/issues/help-slot-road-issue/help-applications",
            json={
                "help_type": "media_coverage",
                "note": "I can write about this.",
                "credential_note": "Reporter.",
            },
            headers={"Authorization": "Bearer other-user"},
        )
        self.assertEqual(unsupported_response.status_code, 400)

        application_response = await self.client.post(
            "/api/v1/issues/help-slot-road-issue/help-applications",
            json={
                "help_type": "legal_help",
                "note": "I can review notices and suggest lawful next steps.",
                "credential_note": "Advocate with civic issue experience.",
            },
            headers={"Authorization": "Bearer other-user"},
        )
        self.assertEqual(application_response.status_code, 201)
        application = application_response.json()
        self.assertEqual(application["status"], IssueHelpApplicationStatus.PENDING_REVIEW)

        public_before_review = await self.client.get("/api/v1/issues/help-slot-road-issue")
        self.assertEqual(public_before_review.status_code, 200)
        self.assertEqual(public_before_review.json()["help_assignments"], [])

        queue_response = await self.client.get(
            "/api/v1/issues/help-applications/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )
        self.assertEqual(queue_response.status_code, 200)
        self.assertEqual(queue_response.json()["total"], 1)
        self.assertEqual(queue_response.json()["items"][0]["help_type"], "legal_help")

        approval_response = await self.client.patch(
            f"/api/v1/issues/help-applications/{application['id']}/review",
            json={"status": "approved", "review_reason": "Credential checked."},
            headers={"Authorization": "Bearer moderator"},
        )
        self.assertEqual(approval_response.status_code, 200)
        self.assertEqual(approval_response.json()["status"], "approved")

        public_after_review = await self.client.get("/api/v1/issues/help-slot-road-issue")
        self.assertEqual(public_after_review.status_code, 200)
        self.assertEqual(
            public_after_review.json()["help_assignments"],
            [
                {
                    "help_type": "legal_help",
                    "user_id": application["applicant_user_id"],
                    "display_name": "Other Citizen",
                    "handle": f"user-{application['applicant_user_id'][:8]}",
                    "status": "active",
                }
            ],
        )

    async def test_approved_issue_request_edit_is_hidden_until_approved(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Original public road issue",
                description="This approved issue is already visible in the public feed.",
                topic="roads",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                latitude=26.1445,
                longitude=91.7362,
                evidence_note="Original road photos.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        approve_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "approved",
                "review_reason": "Enough evidence to publish.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        slug = "original-public-road-issue"
        public_before_edit = await self.client.get(f"/api/v1/issues/{slug}")
        edit_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}",
            json={
                "title": "Updated public road issue",
                "description": "The requester added a more precise public impact description.",
                "topic": "roads",
                "scope": "District",
                "state": "Assam",
                "district": "Guwahati",
                "location": "Guwahati, Assam",
                "latitude": 26.1158,
                "longitude": 91.7086,
                "evidence_note": "New dated road photos and complaint number.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_while_pending = await self.client.get(f"/api/v1/issues/{slug}")
        queue_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )
        revision_approval_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "approved",
                "review_reason": "Updated evidence approved.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        public_after_approval = await self.client.get(f"/api/v1/issues/{slug}")

        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(public_before_edit.status_code, 200)
        self.assertEqual(public_before_edit.json()["title"], "Original public road issue")
        self.assertEqual(edit_response.status_code, 200)
        edited = edit_response.json()
        self.assertEqual(edited["title"], "Original public road issue")
        self.assertEqual(edited["pending_title"], "Updated public road issue")
        self.assertIsNotNone(edited["pending_update_created_at"])
        self.assertEqual(public_while_pending.status_code, 200)
        self.assertEqual(
            public_while_pending.json()["title"],
            "Original public road issue",
        )
        self.assertEqual(queue_response.status_code, 200)
        self.assertEqual(queue_response.json()["items"][0]["id"], request_id)
        self.assertEqual(revision_approval_response.status_code, 200)
        self.assertIsNone(revision_approval_response.json()["pending_update_created_at"])
        self.assertEqual(public_after_approval.status_code, 200)
        self.assertEqual(public_after_approval.json()["title"], "Updated public road issue")
        self.assertEqual(public_after_approval.json()["scope"], "District")

    async def test_attachment_image_publishes_to_feed_after_initial_approval(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="School roof damage",
                description="The classroom roof is damaged after rain and needs repairs.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="Photo from the affected classroom.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload",
            params={"file_name": "roof.jpg"},
            content=b"roof-image",
            headers={
                "Authorization": "Bearer valid-user",
                "Content-Type": "image/jpeg",
            },
        )
        approval_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Image evidence is valid."},
            headers={"Authorization": "Bearer moderator"},
        )
        feed_response = await self.client.get("/api/v1/issues")

        self.assertEqual(upload_response.status_code, 201)
        self.assertEqual(upload_response.json()["status"], "pending_review")
        self.assertEqual(upload_response.json()["visibility"], "private")
        self.assertEqual(approval_response.status_code, 200)
        self.assertEqual(feed_response.status_code, 200)
        issue = feed_response.json()[0]
        self.assertEqual(issue["title"], "School roof damage")
        self.assertEqual(issue["primary_image_file_name"], "roof.jpg")
        self.assertEqual(issue["primary_image_content_type"], "image/jpeg")
        self.assertTrue(issue["primary_image_url"].startswith("https://download.test/"))
        self.assertEqual(issue["evidence_count"], 3)
        self.assertEqual(issue["evidence_files"][0]["file_name"], "roof.jpg")
        self.assertEqual(issue["evidence_files"][0]["attachment_type"], "image")
        self.assertTrue(issue["evidence_files"][0]["url"].startswith("https://download.test/"))
        self.assertNotIn("storage_key", issue["evidence_files"][0])
        self.assertNotIn("internal_reason", issue["evidence_files"][0])
        self.assertNotIn("reviewed_by_user_id", issue["evidence_files"][0])

    async def test_approved_issue_attachment_edit_is_hidden_until_approved(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approved water issue",
                description="This issue is already public without a photo.",
                topic="water",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Initial report without an image.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        approve_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Initial approval."},
            headers={"Authorization": "Bearer moderator"},
        )
        slug = "approved-water-issue"
        public_before_upload = await self.client.get(f"/api/v1/issues/{slug}")
        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload",
            params={"file_name": "waterlogged-road.jpg"},
            content=b"water-image",
            headers={
                "Authorization": "Bearer valid-user",
                "Content-Type": "image/jpeg",
            },
        )
        public_while_pending = await self.client.get(f"/api/v1/issues/{slug}")
        queue_response = await self.client.get(
            "/api/v1/issue-requests/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )
        image_approval_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Photo approved."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_after_approval = await self.client.get(f"/api/v1/issues/{slug}")

        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(public_before_upload.status_code, 200)
        self.assertTrue(
            public_before_upload.json()["primary_image_url"].startswith(
                "https://download.test/"
            )
        )
        self.assertEqual(public_before_upload.json()["evidence_count"], 2)
        self.assertEqual(upload_response.status_code, 201)
        self.assertEqual(upload_response.json()["status"], "pending_review")
        self.assertEqual(public_while_pending.status_code, 200)
        self.assertEqual(
            public_while_pending.json()["primary_image_url"],
            public_before_upload.json()["primary_image_url"],
        )
        self.assertEqual(public_while_pending.json()["evidence_count"], 2)
        self.assertEqual(queue_response.status_code, 200)
        self.assertEqual(queue_response.json()["items"][0]["id"], request_id)
        self.assertEqual(image_approval_response.status_code, 200)
        self.assertIsNone(image_approval_response.json()["pending_update_created_at"])
        self.assertEqual(public_after_approval.status_code, 200)
        published_issue = public_after_approval.json()
        self.assertEqual(published_issue["primary_image_file_name"], "waterlogged-road.jpg")
        self.assertTrue(
            published_issue["primary_image_url"].startswith("https://download.test/")
        )
        self.assertEqual(published_issue["evidence_count"], 3)
        self.assertEqual(
            published_issue["evidence_files"][0]["file_name"],
            "waterlogged-road.jpg",
        )

    async def test_public_issue_media_routes_redirect_to_storage(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Public media issue",
                description="The school needs a visible photo and public evidence.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                evidence_note="Photo from the affected classroom.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        approval_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Image evidence is valid."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_issue = await self.client.get("/api/v1/issues/public-media-issue")
        evidence_id = public_issue.json()["evidence_files"][0]["id"]

        image_response = await self.client.get(
            "/api/v1/media/public/issues/public-media-issue/primary-image",
            follow_redirects=False,
        )
        evidence_response = await self.client.get(
            f"/api/v1/media/public/evidence/{evidence_id}",
            follow_redirects=False,
        )

        self.assertEqual(approval_response.status_code, 200)
        self.assertEqual(image_response.status_code, 307)
        self.assertTrue(
            image_response.headers["location"].startswith("https://download.test/")
        )
        self.assertEqual(evidence_response.status_code, 307)
        self.assertTrue(
            evidence_response.headers["location"].startswith("https://download.test/")
        )

    async def test_public_media_routes_reject_unknown_objects(self) -> None:
        image_response = await self.client.get(
            "/api/v1/media/public/issues/missing-room/primary-image",
            follow_redirects=False,
        )
        evidence_response = await self.client.get(
            "/api/v1/media/public/evidence/missing-attachment",
            follow_redirects=False,
        )

        self.assertEqual(image_response.status_code, 404)
        self.assertEqual(evidence_response.status_code, 404)

    async def test_public_evidence_requires_public_visibility_contract(self) -> None:
        session_factory = self.app.state.db_session_factory
        created_at = datetime(2026, 9, 18, 10, 0, tzinfo=UTC)
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=creator.id,
                title="Evidence visibility issue",
                description="Public evidence should follow status and visibility.",
                topic="roads",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Visibility contract coverage.",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            issue = Issue(
                source_issue_request_id=issue_request.id,
                creator_user_id=creator.id,
                slug="evidence-visibility-issue",
                title="Evidence visibility issue",
                description="Public evidence should follow status and visibility.",
                topic="roads",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Visibility contract coverage.",
            )
            db.add(issue)

            def attachment(
                *,
                file_name: str,
                status: IssueRequestAttachmentStatus,
                visibility: IssueRequestAttachmentVisibility,
                minutes: int,
            ) -> IssueRequestAttachment:
                return IssueRequestAttachment(
                    issue_request_id=issue_request.id,
                    uploader_user_id=creator.id,
                    attachment_type=IssueRequestAttachmentType.IMAGE,
                    file_name=file_name,
                    content_type="image/jpeg",
                    size_bytes=2048,
                    storage_key=f"issue-requests/{issue_request.id}/{file_name}",
                    status=status,
                    visibility=visibility,
                    created_at=created_at + timedelta(minutes=minutes),
                )

            approved_public = attachment(
                file_name="approved-public.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                minutes=1,
            )
            removal_requested_public = attachment(
                file_name="removal-requested-public.jpg",
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                minutes=2,
            )
            hidden = attachment(
                file_name="hidden.jpg",
                status=IssueRequestAttachmentStatus.HIDDEN,
                visibility=IssueRequestAttachmentVisibility.HIDDEN,
                minutes=3,
            )
            pending = attachment(
                file_name="pending.jpg",
                status=IssueRequestAttachmentStatus.PENDING_REVIEW,
                visibility=IssueRequestAttachmentVisibility.PRIVATE,
                minutes=4,
            )
            rejected = attachment(
                file_name="rejected.jpg",
                status=IssueRequestAttachmentStatus.REJECTED,
                visibility=IssueRequestAttachmentVisibility.PRIVATE,
                minutes=5,
            )
            removed = attachment(
                file_name="removed.jpg",
                status=IssueRequestAttachmentStatus.REMOVED,
                visibility=IssueRequestAttachmentVisibility.HIDDEN,
                minutes=6,
            )
            db.add_all(
                [
                    approved_public,
                    removal_requested_public,
                    hidden,
                    pending,
                    rejected,
                    removed,
                ]
            )
            db.flush()
            IssueRepository(db).update_from_issue_request(issue_request=issue_request)
            db.commit()
            approved_public_id = approved_public.id
            removal_requested_public_id = removal_requested_public.id
            hidden_id = hidden.id
            pending_id = pending.id
            rejected_id = rejected.id
            removed_id = removed.id

        public_response = await self.client.get("/api/v1/issues/evidence-visibility-issue")
        approved_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{approved_public_id}",
            follow_redirects=False,
        )
        removal_requested_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{removal_requested_public_id}",
            follow_redirects=False,
        )
        primary_image_response = await self.client.get(
            "/api/v1/media/public/issues/evidence-visibility-issue/primary-image",
            follow_redirects=False,
        )
        hidden_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{hidden_id}",
            follow_redirects=False,
        )
        pending_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{pending_id}",
            follow_redirects=False,
        )
        rejected_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{rejected_id}",
            follow_redirects=False,
        )
        removed_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{removed_id}",
            follow_redirects=False,
        )

        self.assertEqual(public_response.status_code, 200)
        body = public_response.json()
        self.assertEqual(body["primary_image_file_name"], "removal-requested-public.jpg")
        self.assertEqual(
            [item["file_name"] for item in body["evidence_files"]],
            ["removal-requested-public.jpg", "approved-public.jpg"],
        )
        self.assertEqual(body["evidence_count"], 2)
        self.assertEqual(approved_media_response.status_code, 307)
        self.assertEqual(removal_requested_media_response.status_code, 307)
        self.assertEqual(primary_image_response.status_code, 307)
        self.assertEqual(hidden_media_response.status_code, 404)
        self.assertEqual(pending_media_response.status_code, 404)
        self.assertEqual(rejected_media_response.status_code, 404)
        self.assertEqual(removed_media_response.status_code, 404)

        with session_factory() as db:
            stale_primary = db.get(IssueRequestAttachment, removal_requested_public_id)
            assert stale_primary is not None
            stale_primary.status = IssueRequestAttachmentStatus.HIDDEN
            stale_primary.visibility = IssueRequestAttachmentVisibility.HIDDEN
            db.add(stale_primary)
            db.commit()

        stale_primary_response = await self.client.get(
            "/api/v1/media/public/issues/evidence-visibility-issue/primary-image",
            follow_redirects=False,
        )
        stale_detail_response = await self.client.get(
            "/api/v1/issues/evidence-visibility-issue"
        )

        self.assertEqual(stale_primary_response.status_code, 404)
        self.assertEqual(stale_detail_response.status_code, 200)
        self.assertIsNone(stale_detail_response.json()["primary_image_url"])

        with session_factory() as db:
            issue = db.scalar(
                select(Issue).where(Issue.slug == "evidence-visibility-issue")
            )
            assert issue is not None
            removed_attachment = db.get(IssueRequestAttachment, removed_id)
            assert removed_attachment is not None
            issue.primary_image_storage_key = removed_attachment.storage_key
            issue.primary_image_file_name = removed_attachment.file_name
            issue.primary_image_content_type = removed_attachment.content_type
            db.add(issue)
            db.commit()

        removed_primary_response = await self.client.get(
            "/api/v1/media/public/issues/evidence-visibility-issue/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(removed_primary_response.status_code, 404)

    async def test_moderator_can_approve_single_attachment_for_public_issue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Public drainage issue",
                description="This approved issue needs a later image reviewed.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Initial text report.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
        await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Initial approval."},
            headers={"Authorization": "Bearer moderator"},
        )
        upload_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/upload",
            params={"file_name": "drain.jpg"},
            content=b"drain-image",
            headers={
                "Authorization": "Bearer valid-user",
                "Content-Type": "image/jpeg",
            },
        )
        attachment_id = upload_response.json()["id"]
        normal_user_review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/review",
            json={"status": "approved", "review_reason": "Verified image."},
            headers={"Authorization": "Bearer valid-user"},
        )
        moderator_review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/review",
            json={"status": "approved", "review_reason": "Verified image."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_response = await self.client.get("/api/v1/issues/public-drainage-issue")
        request_response = await self.client.get(
            f"/api/v1/issue-requests/{request_id}",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(normal_user_review_response.status_code, 403)
        self.assertEqual(moderator_review_response.status_code, 200)
        self.assertEqual(moderator_review_response.json()["status"], "approved")
        self.assertEqual(moderator_review_response.json()["visibility"], "public")
        self.assertEqual(
            moderator_review_response.json()["reviewed_by_user_id"],
            moderator_id,
        )
        self.assertEqual(
            moderator_review_response.json()["review_reason"],
            "Verified image.",
        )
        self.assertNotIn("storage_key", moderator_review_response.json())
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["primary_image_file_name"], "drain.jpg")
        self.assertEqual(public_response.json()["evidence_count"], 3)
        self.assertIsNone(request_response.json()["pending_update_created_at"])

    async def test_attachment_review_rejects_already_reviewed_evidence(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Attachment re-review issue",
                description="Reviewed evidence should not be reviewed again.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Two photos need review.",
            )
            db.add(issue_request)
            db.flush()
            approved_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approve-once.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/approve-once.jpg",
            )
            rejected_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="reject-once.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/reject-once.jpg",
            )
            db.add_all([approved_attachment, rejected_attachment])
            db.commit()
            request_id = issue_request.id
            approved_attachment_id = approved_attachment.id
            rejected_attachment_id = rejected_attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        approve_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{approved_attachment_id}/review",
            json={"status": "approved", "review_reason": "Verified."},
            headers={"Authorization": "Bearer moderator"},
        )
        reject_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{rejected_attachment_id}/review",
            json={"status": "rejected", "review_reason": "Not relevant."},
            headers={"Authorization": "Bearer moderator"},
        )
        approve_again_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{approved_attachment_id}/review",
            json={"status": "approved", "review_reason": "Reviewed twice."},
            headers={"Authorization": "Bearer moderator"},
        )
        rejected_to_approved_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/attachments/{rejected_attachment_id}/review",
            json={"status": "approved", "review_reason": "Changed mind."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(approve_response.json()["reviewed_by_user_id"], moderator_id)
        self.assertEqual(approve_response.json()["review_reason"], "Verified.")
        self.assertIsNone(approve_response.json()["public_reason"])
        self.assertEqual(reject_response.status_code, 200)
        self.assertEqual(reject_response.json()["reviewed_by_user_id"], moderator_id)
        self.assertEqual(reject_response.json()["review_reason"], "Not relevant.")
        self.assertIsNone(reject_response.json()["public_reason"])
        self.assertEqual(approve_again_response.status_code, 409)
        self.assertEqual(rejected_to_approved_response.status_code, 409)

    async def test_moderator_can_hide_pending_evidence_in_scope(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Pending evidence hide issue",
                description="Pending evidence may need moderation quarantine.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Pending photo needs review.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="pending-hide.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/pending-hide.jpg",
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "privacy_risk",
                "internal_reason": "Contains private phone numbers in the image.",
                "public_reason": "Hidden while evidence is reviewed.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "hidden")
        self.assertEqual(body["visibility"], "hidden")
        self.assertEqual(body["reviewed_by_user_id"], moderator_id)
        self.assertEqual(body["removal_reason_code"], "privacy_risk")
        self.assertEqual(
            body["internal_reason"],
            "Contains private phone numbers in the image.",
        )
        self.assertEqual(body["public_reason"], "Hidden while evidence is reviewed.")
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_HIDDEN,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(event.actor_id, moderator_id)
        self.assertEqual(
            event.reason_code,
            IssueRequestEvidenceReasonCode.PRIVACY_RISK,
        )
        self.assertEqual(
            event.metadata_json,
            {"hide_context": "moderation_quarantine"},
        )

    async def test_moderator_hide_uses_public_suppression_context_for_approved_evidence(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approved evidence hide issue",
                description="Approved evidence may need temporary suppression.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved photo needs review.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approved-hide.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/approved-hide.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "misleading_context",
                "internal_reason": "Approved image is missing location context.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "hidden")
        self.assertEqual(response.json()["visibility"], "hidden")
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_HIDDEN,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(
            event.metadata_json,
            {"hide_context": "public_visibility_suppression"},
        )

    async def test_moderator_hide_removal_requested_evidence_is_emergency_event(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Removal review hide issue",
                description="Removal-requested evidence can require urgent hiding.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Removal requested photo needs urgent handling.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="removal-requested-hide.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=(
                    f"issue-requests/{issue_request.id}/"
                    "removal-requested-hide.jpg"
                ),
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "safety_risk",
                "internal_reason": "Removal-requested evidence exposes a witness.",
                "public_reason": "Hidden while the removal request is reviewed.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "hidden")
        self.assertEqual(response.json()["visibility"], "hidden")
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_EMERGENCY_HIDDEN,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(
            event.metadata_json,
            {"hide_context": "urgent_removal_review_hide"},
        )

    async def test_moderator_hide_requires_scope_and_valid_lifecycle(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Scoped evidence hide issue",
                description="Out-of-scope moderators cannot hide evidence.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Rejected evidence is not hideable.",
            )
            db.add(issue_request)
            db.flush()
            rejected_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="rejected-hide.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/rejected-hide.jpg",
                status=IssueRequestAttachmentStatus.REJECTED,
                visibility=IssueRequestAttachmentVisibility.PRIVATE,
            )
            pending_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="pending-out-of-scope-hide.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=(
                    f"issue-requests/{issue_request.id}/"
                    "pending-out-of-scope-hide.jpg"
                ),
            )
            db.add_all([rejected_attachment, pending_attachment])
            db.commit()
            request_id = issue_request.id
            rejected_attachment_id = rejected_attachment.id
            pending_attachment_id = pending_attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Karnataka")

        out_of_scope_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{pending_attachment_id}/hide",
            json={
                "reason_code": "privacy_risk",
                "internal_reason": "This should fail before lifecycle mutation.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        requester_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{pending_attachment_id}/hide",
            json={
                "reason_code": "privacy_risk",
                "internal_reason": "Requester cannot hide through moderation action.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(out_of_scope_response.status_code, 403)
        self.assertEqual(requester_response.status_code, 403)

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        invalid_state_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{rejected_attachment_id}/hide",
            json={
                "reason_code": "privacy_risk",
                "internal_reason": "Rejected evidence cannot be hidden.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(invalid_state_response.status_code, 409)
        with session_factory() as db:
            events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id.in_(
                            [pending_attachment_id, rejected_attachment_id]
                        ),
                        IssueRequestAttachmentEvent.event_type.in_(
                            [
                                IssueRequestAttachmentEventType.EVIDENCE_HIDDEN,
                                IssueRequestAttachmentEventType.EVIDENCE_EMERGENCY_HIDDEN,
                            ]
                        ),
                    )
                )
            )

        self.assertEqual(events, [])

    async def test_requester_removal_request_rejects_internal_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Requester removal issue",
                description="Requester cannot submit internal moderation notes.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved photo can be requested for removal.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="request-removal.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/request-removal.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/request-removal"
            ),
            json={
                "reason_code": "user_requested_removal",
                "public_reason": "Please review this removal request.",
                "internal_reason": "Requester should not control internal notes.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id == attachment_id,
                        IssueRequestAttachmentEvent.event_type
                        == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED,
                    )
                )
            )

        assert attachment_after is not None
        self.assertEqual(attachment_after.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(events, [])

    async def test_requester_removal_request_keeps_public_evidence_visible(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Removal requested public issue",
                description="Removal requested evidence should stay public by default.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved photo can be requested for removal.",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="removal-requested-still-public.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=(
                    f"issue-requests/{issue_request.id}/"
                    "removal-requested-still-public.jpg"
                ),
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.flush()
            issue = IssueRepository(db).create_from_issue_request(
                issue_request=issue_request,
                approved_by_user_id=admin.id,
                slug="removal-requested-public-issue",
            )
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            issue_slug = issue.slug

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/request-removal"
            ),
            json={
                "reason_code": "user_requested_removal",
                "public_reason": "Please review whether this should remain public.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "removal_requested")
        self.assertEqual(response.json()["visibility"], "public")
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["evidence_count"], 1)
        self.assertEqual(
            public_response.json()["primary_image_file_name"],
            "removal-requested-still-public.jpg",
        )
        self.assertEqual(media_response.status_code, 307)
        self.assertEqual(primary_response.status_code, 307)
        with session_factory() as db:
            event_count = db.scalar(
                select(func.count())
                .select_from(IssueRequestAttachmentEvent)
                .where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED,
                )
            )
        self.assertEqual(event_count, 1)

    async def test_super_moderator_can_deny_evidence_removal_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Deny removal issue",
                description="Super moderator can deny an evidence removal request.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Removal request needs decision.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="deny-removal.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/deny-removal.jpg",
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                public_reason="Requester wants this removed.",
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/deny-removal"
            ),
            json={"public_reason": "This evidence remains part of the record."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "approved")
        self.assertEqual(response.json()["visibility"], "public")
        self.assertEqual(
            response.json()["public_reason"],
            "This evidence remains part of the record.",
        )
        self.assertIsNone(response.json()["internal_reason"])
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_DENIED,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(event.actor_id, super_moderator_id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.REMOVAL_REQUESTED)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            event.public_reason,
            "This evidence remains part of the record.",
        )
        self.assertIsNone(event.internal_reason)

    async def test_super_moderator_can_approve_evidence_removal_request(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approve removal issue",
                description="Super moderator can approve an evidence removal request.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Removal request needs approval.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approve-removal.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/approve-removal.jpg",
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                public_reason="Requester wants this removed.",
                removal_reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/approve-removal"
            ),
            json={
                "reason_code": "user_requested_removal",
                "public_reason": "The removal request was approved.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "removed")
        self.assertEqual(response.json()["visibility"], "hidden")
        self.assertEqual(response.json()["removed_by_user_id"], super_moderator_id)
        self.assertIsNotNone(response.json()["removed_at"])
        self.assertNotEqual(response.json()["storage_cleanup_status"], "completed")
        self.assertEqual(
            response.json()["public_reason"],
            "The removal request was approved.",
        )
        self.assertIsNone(response.json()["internal_reason"])
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_REMOVED,
                )
            )

        assert attachment_after is not None
        self.assertEqual(attachment_after.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )
        self.assertIsNotNone(attachment_after.removed_at)
        self.assertEqual(attachment_after.removed_by_user_id, super_moderator_id)
        self.assertNotEqual(
            attachment_after.storage_cleanup_status,
            IssueRequestStorageCleanupStatus.COMPLETED,
        )
        self.assertIsNotNone(event)
        self.assertEqual(event.actor_id, super_moderator_id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.REMOVAL_REQUESTED)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(
            event.from_visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(
            event.reason_code,
            IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
        )
        self.assertEqual(event.public_reason, "The removal request was approved.")
        self.assertIsNone(event.internal_reason)
        assert event.metadata_json is not None
        self.assertEqual(event.metadata_json["removed_by_user_id"], super_moderator_id)
        self.assertNotEqual(event.metadata_json["storage_cleanup_status"], "completed")

    async def test_approve_removal_rejects_internal_and_lifecycle_fields(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approve removal payload issue",
                description="Payload must not accept lifecycle fields.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Removal request needs approval.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approve-removal-payload.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=(
                    f"issue-requests/{issue_request.id}/approve-removal-payload.jpg"
                ),
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/approve-removal"
            ),
            json={
                "reason_code": "user_requested_removal",
                "public_reason": "The removal request was approved.",
                "internal_reason": "This endpoint must not accept internal notes.",
                "status": "removed",
                "visibility": "hidden",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 422)
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id == attachment_id,
                        IssueRequestAttachmentEvent.event_type
                        == IssueRequestAttachmentEventType.EVIDENCE_REMOVED,
                    )
                )
            )

        assert attachment_after is not None
        self.assertEqual(
            attachment_after.status,
            IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
        )
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(events, [])

    async def test_approved_removal_is_not_publicly_served(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Approved removal public issue",
                description="Removed evidence must disappear from public routes.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Removal should update public evidence.",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="removed-public.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/removed-public.jpg",
                status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                removal_reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
            )
            db.add(attachment)
            db.flush()
            issue = IssueRepository(db).create_from_issue_request(
                issue_request=issue_request,
                approved_by_user_id=super_moderator.id,
                slug="approved-removal-public-issue",
            )
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id
            issue_slug = issue.slug

        before_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        before_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        before_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(before_response.status_code, 200)
        self.assertEqual(
            before_response.json()["primary_image_file_name"],
            "removed-public.jpg",
        )
        self.assertEqual(before_response.json()["evidence_count"], 1)
        self.assertEqual(before_media_response.status_code, 307)
        self.assertEqual(before_primary_response.status_code, 307)

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")
        approval_response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/approve-removal"
            ),
            json={
                "reason_code": "user_requested_removal",
                "public_reason": "The removal request was approved.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(approval_response.status_code, 200)

        after_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        after_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        after_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )
        download_response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/download-url"
            ),
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(after_response.status_code, 200)
        self.assertIsNone(after_response.json()["primary_image_file_name"])
        self.assertEqual(after_response.json()["evidence_count"], 0)
        self.assertEqual(after_media_response.status_code, 404)
        self.assertEqual(after_primary_response.status_code, 404)
        self.assertEqual(download_response.status_code, 404)

    async def test_super_moderator_can_restore_hidden_public_evidence(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Restore hidden evidence issue",
                description="Super moderator can restore eligible hidden evidence.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved evidence is temporarily hidden.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="restore-hidden.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/restore-hidden.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")
        hide_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "misleading_context",
                "internal_reason": "Approved evidence needs context review.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(hide_response.status_code, 200)

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/restore",
            json={
                "internal_reason": "Context review cleared the evidence.",
                "public_reason": "Evidence restored after review.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "approved")
        self.assertEqual(response.json()["visibility"], "public")
        self.assertEqual(
            response.json()["internal_reason"],
            "Context review cleared the evidence.",
        )
        self.assertEqual(response.json()["public_reason"], "Evidence restored after review.")
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_RESTORED,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(event.actor_id, super_moderator_id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.HIDDEN)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(event.from_visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.internal_reason, "Context review cleared the evidence.")
        self.assertEqual(event.public_reason, "Evidence restored after review.")

    async def test_restore_rejects_lifecycle_and_reason_code_fields(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Restore payload issue",
                description="Restore payload must not accept lifecycle fields.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved evidence is temporarily hidden.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="restore-payload.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/restore-payload.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")
        hide_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "misleading_context",
                "internal_reason": "Approved evidence needs context review.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(hide_response.status_code, 200)

        response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/restore",
            json={
                "internal_reason": "Context review cleared the evidence.",
                "public_reason": "Evidence restored after review.",
                "reason_code": "misleading_context",
                "status": "approved",
                "visibility": "public",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 422)
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            restored_events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id == attachment_id,
                        IssueRequestAttachmentEvent.event_type
                        == IssueRequestAttachmentEventType.EVIDENCE_RESTORED,
                    )
                )
            )

        assert attachment_after is not None
        self.assertEqual(attachment_after.status, IssueRequestAttachmentStatus.HIDDEN)
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )
        self.assertEqual(restored_events, [])

    async def test_restored_evidence_is_publicly_served_again(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Restored public issue",
                description="Restored evidence should be public again.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Approved evidence can be restored.",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="restored-public.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/restored-public.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.flush()
            issue = IssueRepository(db).create_from_issue_request(
                issue_request=issue_request,
                approved_by_user_id=super_moderator.id,
                slug="restored-public-issue",
            )
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id
            issue_slug = issue.slug

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")
        hide_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/hide",
            json={
                "reason_code": "misleading_context",
                "internal_reason": "Approved evidence needs context review.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(hide_response.status_code, 200)

        hidden_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        hidden_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        hidden_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(hidden_response.status_code, 200)
        self.assertEqual(hidden_response.json()["evidence_count"], 0)
        self.assertEqual(hidden_media_response.status_code, 404)
        self.assertEqual(hidden_primary_response.status_code, 404)

        restore_response = await self.client.post(
            f"/api/v1/issue-requests/{request_id}/attachments/{attachment_id}/restore",
            json={"internal_reason": "Context review cleared the evidence."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(restore_response.status_code, 200)

        public_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        public_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        public_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["primary_image_file_name"], "restored-public.jpg")
        self.assertEqual(public_response.json()["evidence_count"], 1)
        self.assertEqual(public_media_response.status_code, 307)
        self.assertEqual(public_primary_response.status_code, 307)

    async def test_admin_can_force_remove_evidence(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Force remove issue",
                description="Admin can force remove evidence.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Evidence requires emergency final removal.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="force-remove.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/force-remove.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            admin_id = admin.id

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/force-remove"
            ),
            json={
                "reason_code": "illegal_content",
                "internal_reason": "Evidence contains illegal material.",
                "public_reason": "Evidence removed for policy reasons.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "removed")
        self.assertEqual(response.json()["visibility"], "hidden")
        self.assertEqual(response.json()["removed_by_user_id"], admin_id)
        self.assertIsNotNone(response.json()["removed_at"])
        self.assertEqual(response.json()["removal_reason_code"], "illegal_content")
        self.assertEqual(
            response.json()["internal_reason"],
            "Evidence contains illegal material.",
        )
        self.assertEqual(
            response.json()["public_reason"],
            "Evidence removed for policy reasons.",
        )
        self.assertNotEqual(response.json()["storage_cleanup_status"], "completed")
        with session_factory() as db:
            event = db.scalar(
                select(IssueRequestAttachmentEvent).where(
                    IssueRequestAttachmentEvent.evidence_id == attachment_id,
                    IssueRequestAttachmentEvent.event_type
                    == IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED,
                )
            )

        self.assertIsNotNone(event)
        self.assertEqual(event.actor_id, admin_id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(event.from_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(event.reason_code, IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT)
        self.assertEqual(event.internal_reason, "Evidence contains illegal material.")
        self.assertEqual(event.public_reason, "Evidence removed for policy reasons.")
        assert event.metadata_json is not None
        self.assertEqual(event.metadata_json["removed_by_user_id"], admin_id)
        self.assertNotEqual(event.metadata_json["storage_cleanup_status"], "completed")

    async def test_force_remove_denies_super_moderator(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            super_moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Force remove denied issue",
                description="Super moderator cannot force remove evidence.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Evidence requires admin force removal.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="force-remove-denied.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/force-remove-denied.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            super_moderator_id = super_moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(super_moderator_id, admin_id, state="Assam")

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/force-remove"
            ),
            json={
                "reason_code": "illegal_content",
                "internal_reason": "Evidence contains illegal material.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 403)
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id == attachment_id,
                        IssueRequestAttachmentEvent.event_type
                        == IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED,
                    )
                )
            )

        assert attachment_after is not None
        self.assertEqual(attachment_after.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(events, [])

    async def test_force_remove_rejects_lifecycle_and_cleanup_fields(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Force remove payload issue",
                description="Payload must not accept lifecycle fields.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Evidence requires emergency final removal.",
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="force-remove-payload.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/force-remove-payload.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            _ = admin.id

        response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/force-remove"
            ),
            json={
                "reason_code": "illegal_content",
                "internal_reason": "Evidence contains illegal material.",
                "status": "removed",
                "visibility": "hidden",
                "storage_cleanup_status": "completed",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 422)
        with session_factory() as db:
            attachment_after = db.get(IssueRequestAttachment, attachment_id)
            events = list(
                db.scalars(
                    select(IssueRequestAttachmentEvent).where(
                        IssueRequestAttachmentEvent.evidence_id == attachment_id,
                        IssueRequestAttachmentEvent.event_type
                        == IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED,
                    )
                )
            )

        assert attachment_after is not None
        self.assertEqual(attachment_after.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            attachment_after.visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(events, [])

    async def test_force_removed_evidence_is_not_publicly_served(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Force removed public issue",
                description="Force-removed evidence must disappear from public routes.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Force removal should update public evidence.",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="force-removed-public.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/force-removed-public.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.flush()
            issue = IssueRepository(db).create_from_issue_request(
                issue_request=issue_request,
                approved_by_user_id=admin.id,
                slug="force-removed-public-issue",
            )
            db.commit()
            request_id = issue_request.id
            attachment_id = attachment.id
            issue_slug = issue.slug

        before_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        before_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        before_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )

        self.assertEqual(before_response.status_code, 200)
        self.assertEqual(
            before_response.json()["primary_image_file_name"],
            "force-removed-public.jpg",
        )
        self.assertEqual(before_response.json()["evidence_count"], 1)
        self.assertEqual(before_media_response.status_code, 307)
        self.assertEqual(before_primary_response.status_code, 307)

        force_remove_response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/force-remove"
            ),
            json={
                "reason_code": "illegal_content",
                "internal_reason": "Evidence contains illegal material.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(force_remove_response.status_code, 200)

        after_response = await self.client.get(f"/api/v1/issues/{issue_slug}")
        after_media_response = await self.client.get(
            f"/api/v1/media/public/evidence/{attachment_id}",
            follow_redirects=False,
        )
        after_primary_response = await self.client.get(
            f"/api/v1/media/public/issues/{issue_slug}/primary-image",
            follow_redirects=False,
        )
        download_response = await self.client.post(
            (
                f"/api/v1/issue-requests/{request_id}/attachments/"
                f"{attachment_id}/download-url"
            ),
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(after_response.status_code, 200)
        self.assertIsNone(after_response.json()["primary_image_file_name"])
        self.assertEqual(after_response.json()["evidence_count"], 0)
        self.assertEqual(after_media_response.status_code, 404)
        self.assertEqual(after_primary_response.status_code, 404)
        self.assertEqual(download_response.status_code, 404)

    async def test_issue_request_review_only_bulk_reviews_pending_evidence(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            original_reviewed_at = datetime(2026, 9, 18, 9, 0, tzinfo=UTC)
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Bulk evidence review issue",
                description="Whole request review should only mutate pending evidence.",
                topic="sanitation",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                evidence_note="Mixed review states exist.",
            )
            db.add(issue_request)
            db.flush()
            already_approved = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="already-approved.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/already-approved.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
                reviewed_by_user_id=admin.id,
                review_reason="Previously approved.",
                reviewed_at=original_reviewed_at,
            )
            already_rejected = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.DOCUMENT,
                file_name="already-rejected.pdf",
                content_type="application/pdf",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/already-rejected.pdf",
                status=IssueRequestAttachmentStatus.REJECTED,
                visibility=IssueRequestAttachmentVisibility.PRIVATE,
                reviewed_by_user_id=admin.id,
                review_reason="Previously rejected.",
                reviewed_at=original_reviewed_at,
            )
            pending_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="pending.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=f"issue-requests/{issue_request.id}/pending.jpg",
            )
            db.add_all([already_approved, already_rejected, pending_attachment])
            db.commit()
            request_id = issue_request.id
            already_approved_id = already_approved.id
            already_rejected_id = already_rejected.id
            pending_attachment_id = pending_attachment.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        review_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Request is ready."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(review_response.status_code, 200)
        with session_factory() as db:
            approved = db.get(IssueRequestAttachment, already_approved_id)
            rejected = db.get(IssueRequestAttachment, already_rejected_id)
            pending = db.get(IssueRequestAttachment, pending_attachment_id)

            assert approved is not None
            assert rejected is not None
            assert pending is not None
            self.assertEqual(approved.status, IssueRequestAttachmentStatus.APPROVED)
            self.assertEqual(approved.visibility, IssueRequestAttachmentVisibility.PUBLIC)
            self.assertEqual(approved.reviewed_by_user_id, admin_id)
            self.assertEqual(approved.review_reason, "Previously approved.")
            assert approved.reviewed_at is not None
            self.assertEqual(approved.reviewed_at.replace(tzinfo=UTC), original_reviewed_at)
            self.assertEqual(rejected.status, IssueRequestAttachmentStatus.REJECTED)
            self.assertEqual(rejected.visibility, IssueRequestAttachmentVisibility.PRIVATE)
            self.assertEqual(rejected.reviewed_by_user_id, admin_id)
            self.assertEqual(rejected.review_reason, "Previously rejected.")
            assert rejected.reviewed_at is not None
            self.assertEqual(rejected.reviewed_at.replace(tzinfo=UTC), original_reviewed_at)
            self.assertEqual(pending.status, IssueRequestAttachmentStatus.APPROVED)
            self.assertEqual(pending.visibility, IssueRequestAttachmentVisibility.PUBLIC)
            self.assertEqual(pending.reviewed_by_user_id, moderator_id)
            self.assertEqual(pending.review_reason, "Request is ready.")

    async def test_approving_issue_request_is_idempotent_for_published_issue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Duplicate approval request",
                description="This request should publish only one issue.",
                topic="water",
                scope="District",
                state="Assam",
                district="Guwahati",
                location="Guwahati, Assam",
                evidence_note="",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            creator_id = normal_user.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        self._add_image_evidence(request_id, uploader_user_id=creator_id)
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

    async def test_creating_issue_request_creates_notification_for_owner(self) -> None:
        await self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": "Bearer valid-user"},
        )

        response = await self.client.post(
            "/api/v1/issue-requests",
            json={
                "title": "Street light outage",
                "description": "Street lights are not working near the school road.",
                "topic": "roads",
                "scope": "Ward",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.012,
                "evidence_note": "Photos can be added after submission.",
                "show_creator_name": False,
                "requested_help_types": [],
            },
            headers={"Authorization": "Bearer bootstrap-admin"},
        )
        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(notifications_response.status_code, 200)
        body = notifications_response.json()
        self.assertEqual(body["unread_count"], 1)
        self.assertEqual(body["items"][0]["notification_type"], "issue_request_approved")
        self.assertEqual(body["items"][0]["href"], f"/requests/{response.json()['id']}")

    async def test_issue_request_review_creates_decision_notification(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Water supply issue",
                description="Water supply has been blocked for several days.",
                topic="water",
                scope="Ward",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                latitude=26.322,
                longitude=91.012,
                evidence_note="Local residents can provide photos.",
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id

        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={
                "status": "rejected",
                "review_reason": "Needs clearer location evidence.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        body = notifications_response.json()
        self.assertEqual(body["unread_count"], 1)
        self.assertEqual(body["items"][0]["notification_type"], "issue_request_rejected")
        self.assertIn("Needs clearer location evidence.", body["items"][0]["body"])

    async def test_user_can_mark_notification_read(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            notification = Notification(
                user_id=normal_user.id,
                notification_type="issue_request_submitted",
                title="Issue request submitted",
                body="Your issue request is waiting for review.",
                href="/requests/abc",
                metadata_json={},
            )
            db.add(notification)
            db.commit()
            notification_id = notification.id

        response = await self.client.patch(
            f"/api/v1/notifications/{notification_id}/read",
            headers={"Authorization": "Bearer valid-user"},
        )
        notifications_response = await self.client.get(
            "/api/v1/notifications",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.json()["read_at"])
        self.assertEqual(notifications_response.json()["unread_count"], 0)

    async def test_normal_user_cannot_list_moderation_issues(self) -> None:
        response = await self.client.get(
            "/api/v1/issues/moderation/all",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 403)

    async def test_super_moderator_can_list_assigned_moderation_issues(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add_all(
                [
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="visible-public-issue",
                        title="Visible public issue",
                        description="Moderators should see this open issue.",
                        topic="roads",
                        scope="District",
                        state="Assam",
                        district="Guwahati",
                        location="Guwahati, Assam",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="archived-public-issue",
                        title="Archived public issue",
                        description="Moderators should still see this archived issue.",
                        topic="water",
                        scope="Ward",
                        state="Assam",
                        district="Barpeta",
                        location="Barpeta, Assam",
                        evidence_note="",
                        status=IssueStatus.ARCHIVED,
                    ),
                ]
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.get(
            "/api/v1/issues/moderation/all",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], 2)
        self.assertEqual(
            {item["slug"] for item in body["items"]},
            {"visible-public-issue", "archived-public-issue"},
        )

    async def test_moderator_can_list_own_moderation_issue_only(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.MODERATOR,
            )
            other_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            db.add_all(
                [
                    Issue(
                        creator_user_id=moderator.id,
                        slug="own-public-issue",
                        title="Own public issue",
                        description="Base moderators should see their own rooms.",
                        topic="roads",
                        scope="District",
                        state="Assam",
                        district="Guwahati",
                        location="Guwahati, Assam",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                    Issue(
                        creator_user_id=other_user.id,
                        slug="other-public-issue",
                        title="Other public issue",
                        description="Base moderators should not see other rooms.",
                        topic="roads",
                        scope="District",
                        state="Assam",
                        district="Guwahati",
                        location="Guwahati, Assam",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                ]
            )
            db.commit()

        response = await self.client.get(
            "/api/v1/issues/moderation/all",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["total"], 1)
        self.assertEqual(body["items"][0]["slug"], "own-public-issue")

    async def test_normal_user_needs_clip_upload_grant_for_video_update(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="grant-required-video-issue",
                    title="Grant required video issue",
                    description="Approved issue room that needs clip contributor access.",
                    topic="roads",
                    scope="District",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()
            user_id = normal_user.id

        denied_response = await self.client.post(
            "/api/v1/issues/grant-required-video-issue/video-updates/upload-url",
            json={
                "file_name": "road-update.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        grant_response = await self.client.patch(
            f"/api/v1/admin/users/{user_id}/clip-upload-access",
            json={
                "enabled": True,
                "reason": "Trusted local contributor for launch clips.",
            },
            headers={"Authorization": "Bearer admin"},
        )
        allowed_response = await self.client.post(
            "/api/v1/issues/grant-required-video-issue/video-updates/upload-url",
            json={
                "file_name": "road-update.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(denied_response.status_code, 403)
        self.assertEqual(
            denied_response.json()["detail"],
            "Clip upload access is not enabled for this account.",
        )
        self.assertEqual(grant_response.status_code, 200)
        self.assertIn("issue_video:create", grant_response.json()["active_capabilities"])
        self.assertEqual(
            grant_response.json()["active_capability_grants"][0]["capability"],
            "issue_video:create",
        )
        self.assertEqual(
            grant_response.json()["active_capability_grants"][0]["scope_type"],
            "global",
        )
        self.assertEqual(allowed_response.status_code, 200)

    async def test_state_clip_upload_grant_is_limited_to_matching_issue_state(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add_all(
                [
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="assam-state-grant-issue",
                        title="Assam state grant issue",
                        description="Approved issue room inside Assam.",
                        topic="roads",
                        scope="District",
                        state="Assam",
                        district="Barpeta",
                        location="Barpeta, Assam",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="meghalaya-state-grant-issue",
                        title="Meghalaya state grant issue",
                        description="Approved issue room outside Assam.",
                        topic="roads",
                        scope="District",
                        state="Meghalaya",
                        district="Shillong",
                        location="Shillong, Meghalaya",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                ]
            )
            db.commit()
            user_id = normal_user.id

        grant_response = await self.client.patch(
            f"/api/v1/admin/users/{user_id}/clip-upload-access",
            json={
                "enabled": True,
                "reason": "Trusted Assam contributor for launch clips.",
                "scope_type": "state",
                "state": "Assam",
            },
            headers={"Authorization": "Bearer admin"},
        )
        assam_response = await self.client.post(
            "/api/v1/issues/assam-state-grant-issue/video-updates/upload-url",
            json={
                "file_name": "assam-road-update.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        meghalaya_response = await self.client.post(
            "/api/v1/issues/meghalaya-state-grant-issue/video-updates/upload-url",
            json={
                "file_name": "meghalaya-road-update.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(grant_response.status_code, 200)
        self.assertEqual(
            grant_response.json()["active_capability_grants"][0]["scope_type"],
            "state",
        )
        self.assertEqual(
            grant_response.json()["active_capability_grants"][0]["state"],
            "assam",
        )
        self.assertEqual(assam_response.status_code, 200)
        self.assertEqual(meghalaya_response.status_code, 403)
        self.assertEqual(
            meghalaya_response.json()["detail"],
            "Clip upload access is not enabled for this account.",
        )

    async def test_issue_clip_upload_grant_requires_active_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            user_id = normal_user.id

        response = await self.client.patch(
            f"/api/v1/admin/users/{user_id}/clip-upload-access",
            json={
                "enabled": True,
                "reason": "Trusted contributor for a specific issue room.",
                "scope_type": "issue",
                "issue_id": "missing-issue-id",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Issue room not found.")

    async def test_admin_can_revoke_clip_upload_grant(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()
            user_id = normal_user.id
        self._grant_clip_upload_access(user_id)

        revoke_response = await self.client.patch(
            f"/api/v1/admin/users/{user_id}/clip-upload-access",
            json={
                "enabled": False,
                "reason": "Clip access removed after launch review.",
            },
            headers={"Authorization": "Bearer admin"},
        )

        self.assertEqual(revoke_response.status_code, 200)
        self.assertNotIn(
            "issue_video:create", revoke_response.json()["active_capabilities"]
        )

    async def test_moderator_clip_upload_is_limited_to_assigned_state(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add_all(
                [
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="assam-clip-scope",
                        title="Assam clip scope",
                        description="Assam issue room.",
                        topic="roads",
                        scope="District",
                        state="Assam",
                        district="Barpeta",
                        location="Barpeta, Assam",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                    Issue(
                        creator_user_id=normal_user.id,
                        slug="meghalaya-clip-scope",
                        title="Meghalaya clip scope",
                        description="Meghalaya issue room.",
                        topic="roads",
                        scope="District",
                        state="Meghalaya",
                        district="Shillong",
                        location="Shillong, Meghalaya",
                        evidence_note="",
                        status=IssueStatus.OPEN,
                    ),
                    ModeratorAssignment(
                        user_id=moderator.id,
                        assigned_by_admin_id=admin.id,
                        state="Assam",
                        district=None,
                        topics=[],
                        allowed_actions=[ModeratorAction.CREATE_ISSUE_REQUESTS.value],
                    ),
                ]
            )
            db.commit()

        allowed_response = await self.client.post(
            "/api/v1/issues/assam-clip-scope/video-updates/upload-url",
            json={
                "file_name": "assam.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer moderator"},
        )
        denied_response = await self.client.post(
            "/api/v1/issues/meghalaya-clip-scope/video-updates/upload-url",
            json={
                "file_name": "meghalaya.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(allowed_response.status_code, 200)
        self.assertEqual(denied_response.status_code, 403)
        self.assertEqual(
            denied_response.json()["detail"],
            "You can only upload clips inside your moderator assignment.",
        )

    async def test_user_can_start_and_finalize_video_update_for_processing(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="video-update-issue",
                    title="Video update issue",
                    description="Approved issue room that can receive video updates.",
                    topic="roads",
                    scope="District",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()
            normal_user_id = normal_user.id
        self._grant_clip_upload_access(normal_user_id)

        upload_response = await self.client.post(
            "/api/v1/issues/video-update-issue/video-updates/upload-url",
            json={
                "file_name": "road-update.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(upload_response.status_code, 200)
        upload_body = upload_response.json()
        storage_key = upload_body["storage_key"]
        video_update_id = upload_body["video_update_id"]
        self.assertTrue(storage_key.startswith("issue-video-updates/"))
        with session_factory() as db:
            upload_row = db.get(IssueVideoUpdate, video_update_id)
            self.assertIsNotNone(upload_row)
            assert upload_row is not None
            self.assertEqual(upload_row.status, IssueVideoUpdateStatus.UPLOADING)
            self.assertEqual(upload_row.raw_object_key, storage_key)
            self.assertEqual(upload_row.source_size_bytes, 1024)

        other_user_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/finalize",
            json={
                "title": "Water still standing after repair",
                "caption": "Short update from the road edge.",
                "video_width": 720,
                "video_height": 1280,
                "duration_seconds": 45,
            },
            headers={"Authorization": "Bearer other-user"},
        )
        self.assertEqual(other_user_response.status_code, 404)

        finalize_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/finalize",
            json={
                "title": "Water still standing after repair",
                "caption": "Short update from the road edge.",
                "video_width": 720,
                "video_height": 1280,
                "duration_seconds": 45,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/video-updates")
        my_uploads_response = await self.client.get(
            "/api/v1/video-updates/my",
            headers={"Authorization": "Bearer valid-user"},
        )
        other_uploads_response = await self.client.get(
            "/api/v1/video-updates/my",
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(finalize_response.status_code, 200)
        body = finalize_response.json()
        self.assertEqual(body["id"], video_update_id)
        self.assertEqual(body["status"], "processing")
        self.assertIsNone(body["video_url"])
        self.assertEqual(body["raw_object_key"], storage_key)
        self.assertEqual(body["source_size_bytes"], 1024)
        self.assertIsNone(body["processed_object_key"])
        self.assertIsNone(body["thumbnail_object_key"])
        self.assertIsNone(body["cdn_url"])
        self.assertEqual(body["duration_seconds"], 45)
        self.assertIsNone(body["processed_size_bytes"])
        self.assertIsNone(body["moderation_status"])
        self.assertIsNone(body["moderation_reason"])
        self.assertIsNone(body["processing_error"])
        self.assertIsNone(body["published_at"])
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["total"], 0)
        self.assertEqual(my_uploads_response.status_code, 200)
        self.assertEqual(my_uploads_response.json()["total"], 1)
        self.assertEqual(my_uploads_response.json()["items"][0]["id"], video_update_id)
        self.assertEqual(my_uploads_response.json()["items"][0]["status"], "processing")
        self.assertEqual(other_uploads_response.status_code, 200)
        self.assertEqual(other_uploads_response.json()["total"], 0)

        repeat_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/finalize",
            json={
                "title": "Water still standing after repair",
                "caption": "Short update from the road edge.",
                "video_width": 720,
                "video_height": 1280,
                "duration_seconds": 45,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(repeat_response.status_code, 409)

    async def test_video_update_upload_session_rejects_product_hunt_source_size_cap(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="video-size-cap-issue",
                    title="Video size cap issue",
                    description="Approved issue room that enforces Product Hunt clip caps.",
                    topic="roads",
                    scope="District",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()
            normal_user_id = normal_user.id
        self._grant_clip_upload_access(normal_user_id)

        response = await self.client.post(
            "/api/v1/issues/video-size-cap-issue/video-updates/upload-url",
            json={
                "file_name": "too-large.mp4",
                "content_type": "video/mp4",
                "size_bytes": (10 * 1024 * 1024) + 1,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "Video updates must be 10 MB or smaller for the Product Hunt launch cap.",
        )

    async def test_video_update_accepts_landscape_dimensions_for_processing(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=normal_user.id,
                slug="landscape-video-issue",
                title="Landscape video issue",
                description="Approved issue room that accepts landscape videos for processing.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.commit()
            issue_id = issue.id
            normal_user_id = normal_user.id
        self._grant_clip_upload_access(normal_user_id)

        response = await self.client.post(
            "/api/v1/issues/landscape-video-issue/video-updates",
            json={
                "title": "Landscape update",
                "caption": "",
                "video_storage_key": f"issue-video-updates/{issue_id}/landscape.mp4",
                "video_file_name": "landscape.mp4",
                "video_content_type": "video/mp4",
                "video_size_bytes": 1024,
                "video_width": 1280,
                "video_height": 720,
                "duration_seconds": 30,
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "processing")
        self.assertEqual(body["video_width"], 1280)
        self.assertEqual(body["video_height"], 720)
        self.assertEqual(body["duration_seconds"], 30)
        self.assertIsNone(body["video_url"])

    async def test_public_video_update_feed_only_lists_approved_updates(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            normal_user.username = "citizen-one"
            issue = Issue(
                creator_user_id=normal_user.id,
                slug="approved-video-feed-issue",
                title="Approved video feed issue",
                description="Approved issue room with reviewed video updates.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            db.add_all(
                [
                    IssueVideoUpdate(
                        issue_id=issue.id,
                        creator_user_id=normal_user.id,
                        title="Approved field update",
                        caption="This approved update should be public.",
                        video_storage_key=f"issue-video-updates/{issue.id}/approved.mp4",
                        video_file_name="approved.mp4",
                        video_content_type="video/mp4",
                        video_size_bytes=2048,
                        video_width=720,
                        video_height=1280,
                        status=IssueVideoUpdateStatus.APPROVED,
                    ),
                    IssueVideoUpdate(
                        issue_id=issue.id,
                        creator_user_id=normal_user.id,
                        title="Pending field update",
                        caption="This pending update should stay hidden.",
                        video_storage_key=f"issue-video-updates/{issue.id}/pending.mp4",
                        video_file_name="pending.mp4",
                        video_content_type="video/mp4",
                        video_size_bytes=2048,
                        video_width=720,
                        video_height=1280,
                        status=IssueVideoUpdateStatus.SUBMITTED,
                    ),
                ]
            )
            db.commit()

        response = await self.client.get("/api/v1/video-updates")
        issue_response = await self.client.get(
            "/api/v1/issues/approved-video-feed-issue/video-updates"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)
        self.assertEqual(response.json()["items"][0]["title"], "Approved field update")
        self.assertEqual(response.json()["items"][0]["video_width"], 720)
        self.assertEqual(issue_response.status_code, 200)
        self.assertEqual(len(issue_response.json()), 1)

    async def test_user_can_report_approved_video_update_once_with_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            reporter = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="reportable-video-issue",
                title="Reportable video issue",
                description="Approved issue room with a public video.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Public update",
                caption="This update can receive a public report.",
                video_storage_key=f"issue-video-updates/{issue.id}/public.mp4",
                video_file_name="public.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id
            reporter_id = reporter.id

        response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.WRONG_ISSUE,
                "message": "This appears to be from a different room.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                "message": "The caption does not match what is in the clip.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(response.json()["id"], second_response.json()["id"])
        self.assertEqual(second_response.json()["reporter_user_id"], reporter_id)
        self.assertEqual(second_response.json()["reason"], "false_or_misleading")

    async def test_video_update_escalates_to_review_after_report_threshold(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_third",
                email="third@example.com",
                display_name="Third Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_fourth",
                email="fourth@example.com",
                display_name="Fourth Citizen",
            )
            fifth_reporter = UserRepository(db).create_clerk_user(
                clerk_user_id="user_fifth",
                email="fifth@example.com",
                display_name="Fifth Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="reported-video-escalation-issue",
                title="Reported video escalation issue",
                description="Approved issue room with a public clip.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Clip that crosses report threshold",
                caption="This clip should stay live but require moderator review.",
                video_storage_key=f"issue-video-updates/{issue.id}/threshold.mp4",
                safety_frame_object_keys=[
                    f"processed-video-updates/{issue.id}/review-frames/frame-001.jpg",
                    f"processed-video-updates/{issue.id}/review-frames/frame-002.jpg",
                ],
                video_file_name="threshold.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            creator_id = creator.id
            moderator_id = moderator.id
            admin_id = admin.id
            fifth_reporter_id = fifth_reporter.id
            video_update_id = video_update.id
            other_user_id = db.scalar(
                select(User.id).where(User.clerk_user_id == "user_other")
            )

        self_report_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.OTHER,
                "message": "Trying to report my own clip.",
            },
            headers={"Authorization": "Bearer creator-user"},
        )
        self.assertEqual(self_report_response.status_code, 400)

        for token in ("valid-user", "other-user", "third-user", "fourth-user"):
            response = await self.client.post(
                f"/api/v1/video-updates/{video_update_id}/reports",
                json={
                    "reason": IssueVideoUpdateReportReason.SENSITIVE_OR_PRIVATE,
                    "message": "This clip should be reviewed.",
                },
                headers={"Authorization": f"Bearer {token}"},
            )
            self.assertEqual(response.status_code, 201)

        before_threshold_response = await self.client.get("/api/v1/video-updates")
        self.assertEqual(before_threshold_response.status_code, 200)
        self.assertEqual(before_threshold_response.json()["total"], 1)
        self.assertIsNone(
            before_threshold_response.json()["items"][0]["report_escalated_at"]
        )

        threshold_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.HARASSMENT_OR_ABUSE,
                "message": "This crosses the public safety threshold.",
            },
            headers={"Authorization": "Bearer fifth-user"},
        )
        assert other_user_id is not None
        self._grant_clip_upload_access(other_user_id)
        after_threshold_response = await self.client.get("/api/v1/video-updates")
        report_queue_response = await self.client.get(
            "/api/v1/issues/moderation/reports?target_type=video_update",
            headers={"Authorization": "Bearer moderator"},
        )
        upload_response = await self.client.post(
            "/api/v1/issues/reported-video-escalation-issue/video-updates/upload-url",
            json={
                "file_name": "next.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(threshold_response.status_code, 201)
        self.assertEqual(after_threshold_response.status_code, 200)
        self.assertEqual(after_threshold_response.json()["total"], 1)
        self.assertEqual(report_queue_response.status_code, 200)
        report_item = report_queue_response.json()["items"][0]
        self.assertEqual(len(report_item["safety_frame_object_keys"]), 2)
        self.assertEqual(len(report_item["safety_frame_urls"]), 2)
        self.assertTrue(report_item["safety_frame_urls"][0].startswith("https://download.test/"))
        self.assertEqual(
            after_threshold_response.json()["items"][0]["status"],
            "approved",
        )
        self.assertIsNotNone(
            after_threshold_response.json()["items"][0]["report_escalated_at"]
        )
        self.assertEqual(upload_response.status_code, 200)

        with session_factory() as db:
            escalated_video = db.get(IssueVideoUpdate, video_update_id)
            clip_creator = db.get(User, creator_id)
            creator_notifications = db.scalars(
                select(Notification).where(Notification.user_id == creator_id)
            ).all()
            reviewer_notifications = db.scalars(
                select(Notification).where(
                    Notification.user_id.in_([moderator_id, admin_id])
                )
            ).all()
            audit_event = db.scalar(
                select(AuditLog).where(
                    AuditLog.event_type == "issue_video_update.report_escalated"
                )
            )

        self.assertIsNotNone(escalated_video)
        self.assertEqual(escalated_video.status, IssueVideoUpdateStatus.APPROVED)
        self.assertIsNotNone(escalated_video.report_escalated_at)
        self.assertEqual(escalated_video.report_escalation_count, 5)
        self.assertIn(
            "5 public reports",
            escalated_video.report_escalation_reason or "",
        )
        self.assertIsNotNone(clip_creator)
        self.assertIsNone(clip_creator.video_upload_paused_until)
        self.assertEqual(creator_notifications, [])
        self.assertEqual(
            {notification.notification_type for notification in reviewer_notifications},
            {"moderation_review_needed"},
        )
        self.assertIsNotNone(audit_event)
        self.assertEqual(audit_event.actor_user_id, fifth_reporter_id)
        self.assertEqual(audit_event.target_user_id, creator_id)

    async def test_user_can_report_open_issue_once_with_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            reporter = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="reportable-issue",
                title="Reportable issue",
                description="Approved issue room that can receive public reports.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.commit()
            reporter_id = reporter.id

        response = await self.client.post(
            "/api/v1/issues/reportable-issue/reports",
            json={
                "reason": IssueVideoUpdateReportReason.SENSITIVE_OR_PRIVATE,
                "message": "This includes private citizen information.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.post(
            "/api/v1/issues/reportable-issue/reports",
            json={
                "reason": IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                "message": "The location claim appears wrong.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(response.json()["id"], second_response.json()["id"])
        self.assertEqual(second_response.json()["reporter_user_id"], reporter_id)
        self.assertEqual(second_response.json()["reason"], "false_or_misleading")
        self.assertEqual(second_response.json()["issue_slug"], "reportable-issue")

    async def test_user_can_report_visible_comment_once_with_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            commenter = UserRepository(db).create_clerk_user(
                clerk_user_id="user_commenter",
                email="commenter@example.com",
                display_name="Commenter",
            )
            reporter = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="comment-report-issue",
                title="Comment report issue",
                description="Approved issue room with a visible comment.",
                topic="water",
                scope="Locality",
                location="Barpeta, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            comment = IssueComment(
                issue_id=issue.id,
                author_user_id=commenter.id,
                body="Visible public comment to report.",
                status=IssueCommentStatus.VISIBLE,
            )
            db.add(comment)
            db.commit()
            comment_id = comment.id
            reporter_id = reporter.id

        response = await self.client.post(
            f"/api/v1/issues/comments/{comment_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.HARASSMENT_OR_ABUSE,
                "message": "This comment targets a private person.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        second_response = await self.client.post(
            f"/api/v1/issues/comments/{comment_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.SPAM,
                "message": "The same text is being posted repeatedly.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(response.json()["id"], second_response.json()["id"])
        self.assertEqual(second_response.json()["reporter_user_id"], reporter_id)
        self.assertEqual(second_response.json()["reason"], "spam")
        self.assertEqual(second_response.json()["comment_id"], comment_id)
        self.assertEqual(second_response.json()["issue_slug"], "comment-report-issue")

    async def test_moderator_can_list_public_content_report_queue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="reported-content-issue",
                title="Reported content issue",
                description="Approved issue room with multiple reported surfaces.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            comment = IssueComment(
                issue_id=issue.id,
                author_user_id=creator.id,
                body="Visible comment that can be reported.",
                status=IssueCommentStatus.VISIBLE,
            )
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Reported clip",
                caption="Clip caption that can be reported.",
                video_storage_key=f"issue-video-updates/{issue.id}/reported.mp4",
                video_file_name="reported.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add_all([comment, video_update])
            db.commit()
            comment_id = comment.id
            video_update_id = video_update.id

        await self.client.post(
            "/api/v1/issues/reported-content-issue/reports",
            json={
                "reason": IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                "message": "The issue title may be misleading.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        await self.client.post(
            f"/api/v1/issues/comments/{comment_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.HARASSMENT_OR_ABUSE,
                "message": "The comment targets someone.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.SENSITIVE_OR_PRIVATE,
                "message": "The clip shows private information.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        forbidden_response = await self.client.get(
            "/api/v1/issues/moderation/reports",
            headers={"Authorization": "Bearer valid-user"},
        )
        response = await self.client.get(
            "/api/v1/issues/moderation/reports",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(forbidden_response.status_code, 403)
        self.assertEqual(response.status_code, 200)
        page = response.json()
        self.assertEqual(page["total"], 3)
        self.assertEqual(
            {item["target_type"] for item in page["items"]},
            {"issue", "comment", "video_update"},
        )
        self.assertEqual({item["status"] for item in page["items"]}, {"pending_review"})
        self.assertTrue(
            all(item["issue_slug"] == "reported-content-issue" for item in page["items"])
        )

    async def test_moderator_can_mark_content_report_handled(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="handled-report-issue",
                title="Handled report issue",
                description="Approved issue room with a report to resolve.",
                topic="water",
                scope="Locality",
                location="Barpeta, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.commit()
            moderator_id = moderator.id

        report_response = await self.client.post(
            "/api/v1/issues/handled-report-issue/reports",
            json={
                "reason": IssueVideoUpdateReportReason.SPAM,
                "message": "This issue looks spammy.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        report_id = report_response.json()["id"]

        review_response = await self.client.patch(
            f"/api/v1/issues/moderation/reports/issue/{report_id}",
            json={
                "status": "dismissed",
                "review_reason": "Reviewed and no action is needed.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        pending_response = await self.client.get(
            "/api/v1/issues/moderation/reports",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(review_response.status_code, 200)
        self.assertEqual(review_response.json()["status"], "dismissed")
        self.assertEqual(review_response.json()["reviewed_by_user_id"], moderator_id)
        self.assertEqual(
            review_response.json()["review_reason"],
            "Reviewed and no action is needed.",
        )
        self.assertEqual(pending_response.status_code, 200)
        self.assertEqual(pending_response.json()["total"], 0)

    async def test_moderator_can_hide_reported_content_from_report_queue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="target-action-report-issue",
                title="Target action report issue",
                description="Approved issue room with reported public content.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            comment = IssueComment(
                issue_id=issue.id,
                author_user_id=creator.id,
                body="Visible reported comment.",
                status=IssueCommentStatus.VISIBLE,
            )
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Reported clip to hide",
                caption="Clip caption to hide.",
                video_storage_key=f"issue-video-updates/{issue.id}/hide-report.mp4",
                video_file_name="hide-report.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add_all([comment, video_update])
            db.commit()
            issue_id = issue.id
            comment_id = comment.id
            video_update_id = video_update.id
            creator_id = creator.id
            moderator_id = moderator.id

        issue_report_response = await self.client.post(
            "/api/v1/issues/target-action-report-issue/reports",
            json={
                "reason": IssueVideoUpdateReportReason.SENSITIVE_OR_PRIVATE,
                "message": "The issue includes private information.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        comment_report_response = await self.client.post(
            f"/api/v1/issues/comments/{comment_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.HARASSMENT_OR_ABUSE,
                "message": "The comment should be hidden.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        video_report_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                "message": "The clip should be hidden.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )

        forbidden_response = await self.client.patch(
            (
                "/api/v1/issues/moderation/reports/issue/"
                f"{issue_report_response.json()['id']}/target-action"
            ),
            json={
                "action": "hide",
                "reason": "Normal users cannot hide reported content.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        issue_action_response = await self.client.patch(
            (
                "/api/v1/issues/moderation/reports/issue/"
                f"{issue_report_response.json()['id']}/target-action"
            ),
            json={
                "action": "hide",
                "reason": "Private information should not remain public.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        comment_action_response = await self.client.patch(
            (
                "/api/v1/issues/moderation/reports/comment/"
                f"{comment_report_response.json()['id']}/target-action"
            ),
            json={
                "action": "hide",
                "reason": "Harassing comment removed from public view.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        video_action_response = await self.client.patch(
            (
                "/api/v1/issues/moderation/reports/video_update/"
                f"{video_report_response.json()['id']}/target-action"
            ),
            json={
                "action": "hide",
                "reason": "Misleading clip removed from public view.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(forbidden_response.status_code, 403)
        self.assertEqual(issue_action_response.status_code, 200)
        self.assertEqual(comment_action_response.status_code, 200)
        self.assertEqual(video_action_response.status_code, 200)
        self.assertEqual(issue_action_response.json()["status"], "actioned")
        self.assertEqual(comment_action_response.json()["status"], "actioned")
        self.assertEqual(video_action_response.json()["status"], "actioned")
        self.assertEqual(
            issue_action_response.json()["review_reason"],
            "Private information should not remain public.",
        )
        self.assertEqual(issue_action_response.json()["reviewed_by_user_id"], moderator_id)

        with session_factory() as db:
            hidden_issue = db.get(Issue, issue_id)
            hidden_comment = db.get(IssueComment, comment_id)
            hidden_video = db.get(IssueVideoUpdate, video_update_id)
            audit_events = db.scalars(
                select(AuditLog).where(
                    AuditLog.event_type == "content_report.target_hidden"
                )
            ).all()
            notifications = db.scalars(
                select(Notification)
                .where(Notification.user_id == creator_id)
                .order_by(Notification.created_at)
            ).all()

        self.assertEqual(hidden_issue.status, IssueStatus.ARCHIVED)
        self.assertEqual(hidden_comment.status, IssueCommentStatus.HIDDEN)
        self.assertEqual(hidden_video.status, IssueVideoUpdateStatus.HIDDEN)
        self.assertEqual(hidden_comment.reviewed_by_user_id, moderator_id)
        self.assertEqual(hidden_video.reviewed_by_user_id, moderator_id)
        self.assertEqual(hidden_comment.review_reason, "Harassing comment removed from public view.")
        self.assertEqual(hidden_video.review_reason, "Misleading clip removed from public view.")
        self.assertEqual(len(audit_events), 3)
        self.assertTrue(
            all(
                event.metadata_json["target_type"]
                in {"issue", "comment", "video_update"}
                for event in audit_events
            )
        )
        self.assertEqual(len(notifications), 3)
        self.assertEqual(
            {notification.notification_type for notification in notifications},
            {"reported_content_hidden"},
        )
        self.assertEqual(
            {notification.metadata_json["target_type"] for notification in notifications},
            {"issue", "comment", "video_update"},
        )
        self.assertTrue(
            all(
                notification.href
                in {
                    "/issues/target-action-report-issue",
                    "/issues/target-action-report-issue#discussion",
                    "/issues/target-action-report-issue#clips",
                }
                for notification in notifications
            )
        )
        self.assertTrue(
            all(
                notification.metadata_json["reason"]
                in {
                    "Private information should not remain public.",
                    "Harassing comment removed from public view.",
                    "Misleading clip removed from public view.",
                }
                for notification in notifications
            )
        )

    async def test_moderator_can_restore_hidden_clip_from_report_queue(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_creator",
                email="creator@example.com",
                display_name="Creator",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="restore-video-report-issue",
                title="Restore video report issue",
                description="Approved issue room with a hidden clip report.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Hidden clip to restore",
                caption="This clip was hidden and can be restored.",
                video_storage_key=f"issue-video-updates/{issue.id}/restore.mp4",
                video_file_name="restore.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.HIDDEN,
                review_reason="Temporarily hidden during review.",
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id
            creator_id = creator.id
            moderator_id = moderator.id

        report_response = await self.client.post(
            f"/api/v1/video-updates/{video_update_id}/reports",
            json={
                "reason": IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                "message": "This report exists from before the clip was hidden.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        self.assertEqual(report_response.status_code, 404)

        with session_factory() as db:
            report = IssueVideoUpdateReport(
                video_update_id=video_update_id,
                reporter_user_id=db.scalar(
                    select(User.id).where(User.clerk_user_id == "user_123")
                ),
                reason=IssueVideoUpdateReportReason.FALSE_OR_MISLEADING,
                message="This report exists from before the clip was hidden.",
            )
            db.add(report)
            db.commit()
            report_id = report.id

        response = await self.client.patch(
            f"/api/v1/issues/moderation/reports/video_update/{report_id}/target-action",
            json={
                "action": "restore",
                "reason": "Moderator reviewed the report and restored the clip.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "actioned")
        self.assertEqual(response.json()["reviewed_by_user_id"], moderator_id)

        with session_factory() as db:
            restored_video = db.get(IssueVideoUpdate, video_update_id)
            audit_log = db.scalar(
                select(AuditLog).where(
                    AuditLog.event_type == "content_report.target_restored"
                )
            )

        self.assertIsNotNone(restored_video)
        self.assertEqual(restored_video.status, IssueVideoUpdateStatus.APPROVED)
        self.assertEqual(restored_video.reviewed_by_user_id, moderator_id)
        self.assertEqual(
            restored_video.review_reason,
            "Moderator reviewed the report and restored the clip.",
        )
        self.assertIsNotNone(audit_log)
        assert audit_log is not None
        self.assertEqual(audit_log.target_user_id, creator_id)

    async def test_moderator_can_hide_video_update_with_structured_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="hide-video-issue",
                title="Hide video issue",
                description="Approved issue room with a video to hide.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Video to hide",
                caption="This update should leave the public feed.",
                video_storage_key=f"issue-video-updates/{issue.id}/hide.mp4",
                video_file_name="hide.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id

        response = await self.client.patch(
            f"/api/v1/video-updates/moderation/{video_update_id}",
            json={
                "status": IssueVideoUpdateStatus.HIDDEN,
                "review_reason": "Contains private information in the video.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        public_response = await self.client.get("/api/v1/video-updates")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "hidden")
        self.assertEqual(
            response.json()["review_reason"],
            "Contains private information in the video.",
        )
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["items"], [])

    async def test_video_update_hide_requires_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="reason-required-video-issue",
                title="Reason required video issue",
                description="Approved issue room with a video review.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Video needs review",
                caption="This update requires a reason when hidden.",
                video_storage_key=f"issue-video-updates/{issue.id}/reason.mp4",
                video_file_name="reason.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id

        response = await self.client.patch(
            f"/api/v1/video-updates/moderation/{video_update_id}",
            json={"status": IssueVideoUpdateStatus.HIDDEN, "review_reason": ""},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_moderator_can_delete_video_update_with_audit_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="delete-video-issue",
                title="Delete video issue",
                description="Approved issue room with a video to delete.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Video to delete",
                caption="This update should be deleted by moderation.",
                video_storage_key=f"issue-video-updates/{issue.id}/delete.mp4",
                video_file_name="delete.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id

        response = await self.client.request(
            "DELETE",
            f"/api/v1/video-updates/moderation/{video_update_id}",
            json={"reason": "Uploaded video exposes private personal information."},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 204)
        with session_factory() as db:
            self.assertIsNone(db.get(IssueVideoUpdate, video_update_id))
            audit_log = db.scalar(
                select(AuditLog).where(
                    AuditLog.event_type == "issue_video_update.deleted"
                )
            )
            self.assertIsNotNone(audit_log)
            assert audit_log is not None
            self.assertEqual(audit_log.metadata_json["reason"], "Uploaded video exposes private personal information.")

    async def test_creator_can_delete_own_video_update_with_audit_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="creator-delete-video-issue",
                title="Creator delete video issue",
                description="Approved issue room with a creator-owned video.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Creator video to delete",
                caption="This update should be deleted by its creator.",
                video_storage_key=f"issue-video-updates/{issue.id}/creator-delete.mp4",
                video_file_name="creator-delete.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            creator_id = creator.id
            video_update_id = video_update.id

        response = await self.client.request(
            "DELETE",
            f"/api/v1/video-updates/{video_update_id}",
            json={"reason": "Uploader removed this clip from Croxz."},
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 204)
        with session_factory() as db:
            self.assertIsNone(db.get(IssueVideoUpdate, video_update_id))
            audit_log = db.scalar(
                select(AuditLog).where(
                    AuditLog.event_type == "issue_video_update.deleted_by_creator"
                )
            )
            self.assertIsNotNone(audit_log)
            assert audit_log is not None
            self.assertEqual(audit_log.actor_user_id, creator_id)
            self.assertEqual(
                audit_log.metadata_json["reason"],
                "Uploader removed this clip from Croxz.",
            )

    async def test_other_user_cannot_delete_video_update(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="protected-video-delete-issue",
                title="Protected video delete issue",
                description="Approved issue room with a creator-owned video.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="",
                status=IssueStatus.OPEN,
            )
            db.add(issue)
            db.flush()
            video_update = IssueVideoUpdate(
                issue_id=issue.id,
                creator_user_id=creator.id,
                title="Protected creator video",
                caption="Another user should not delete this update.",
                video_storage_key=f"issue-video-updates/{issue.id}/protected-delete.mp4",
                video_file_name="protected-delete.mp4",
                video_content_type="video/mp4",
                video_size_bytes=2048,
                video_width=720,
                video_height=1280,
                status=IssueVideoUpdateStatus.APPROVED,
            )
            db.add(video_update)
            db.commit()
            video_update_id = video_update.id

        response = await self.client.request(
            "DELETE",
            f"/api/v1/video-updates/{video_update_id}",
            json={"reason": "Trying to remove someone else's video."},
            headers={"Authorization": "Bearer other-user"},
        )

        self.assertEqual(response.status_code, 403)
        with session_factory() as db:
            self.assertIsNotNone(db.get(IssueVideoUpdate, video_update_id))

    async def test_moderator_can_archive_issue_from_public_view_with_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="hide-this-public-issue",
                    title="Hide this public issue",
                    description="Moderators need to remove this from public view.",
                    topic="roads",
                    scope="District",
                    state="Assam",
                    district="Guwahati",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        response = await self.client.patch(
            "/api/v1/issues/moderation/hide-this-public-issue/status",
            json={
                "status": "archived",
                "reason": "Sensitive details need review before public display.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        public_response = await self.client.get(
            "/api/v1/issues/hide-this-public-issue",
        )
        staff_response = await self.client.get(
            "/api/v1/issues/moderation/all?status=archived",
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "archived")
        self.assertEqual(public_response.status_code, 404)
        self.assertEqual(staff_response.status_code, 200)
        self.assertEqual(staff_response.json()["items"][0]["slug"], "hide-this-public-issue")

    async def test_moderation_issue_status_change_requires_reason(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="needs-status-reason",
                    title="Needs status reason",
                    description="Status changes need accountability.",
                    topic="roads",
                    scope="District",
                    location="Guwahati, Assam",
                    evidence_note="",
                    status=IssueStatus.OPEN,
                )
            )
            db.commit()

        response = await self.client.patch(
            "/api/v1/issues/moderation/needs-status-reason/status",
            json={"status": "archived", "reason": ""},
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_approved_attachment_is_hidden_until_issue_request_is_approved(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=normal_user.id,
                title="Pending request with approved attachment",
                description="Evidence can be approved independently but must not publish first.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="Photo evidence was reviewed before the main issue.",
            )
            db.add(issue_request)
            db.flush()
            issue = Issue(
                source_issue_request_id=issue_request.id,
                creator_user_id=normal_user.id,
                slug="pending-request-with-approved-attachment",
                title="Pending request with approved attachment",
                description="This open row must stay hidden until the source request is approved.",
                topic="roads",
                scope="District",
                location="Guwahati, Assam",
                evidence_note="Photo evidence was reviewed before the main issue.",
            )
            db.add(issue)
            attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=normal_user.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="reviewed-before-main-approval.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key=(
                    f"issue-requests/{issue_request.id}/"
                    "reviewed-before-main-approval.jpg"
                ),
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            db.add(attachment)
            db.commit()
            attachment_id = attachment.id

        list_response = await self.client.get("/api/v1/issues")
        detail_response = await self.client.get(
            "/api/v1/issues/pending-request-with-approved-attachment"
        )
        evidence_support_response = await self.client.post(
            f"/api/v1/issues/evidence/{attachment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(list_response.json(), [])
        self.assertEqual(detail_response.status_code, 404)
        self.assertEqual(evidence_support_response.status_code, 404)

    async def test_approved_issue_list_is_public(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="public-water-issue",
                    title="Public water issue",
                    description="Approved issues should be readable without sign-in.",
                    topic="water",
                    issue_type="service_failure",
                    short_summary="Approved issue is readable without sign-in.",
                    urgency_level="low",
                    why_now="This is part of the public issue room listing.",
                    public_interest_reason="The issue room is visible for public accountability.",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="Waterlogged public road.",
                )
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="public-emergency-issue",
                    title="Public emergency issue",
                    description="Emergency issues should appear before lower urgency public rooms.",
                    topic="safety",
                    issue_type="public_safety_risk",
                    short_summary="Emergency room should rank ahead of low urgency.",
                    urgency_level="emergency",
                    why_now="Immediate safety risk needs attention before low urgency issues.",
                    public_interest_reason="The room affects public safety and shared infrastructure.",
                    scope="Locality",
                    location="Guwahati, Assam",
                    evidence_note="Emergency field report.",
                )
            )
            db.commit()

        response = await self.client.get("/api/v1/issues")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["slug"], "public-emergency-issue")
        self.assertEqual(response.json()[0]["urgency_level"], "emergency")

    async def test_approved_issue_detail_is_public_by_slug(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="hatigaon-waterloggin",
                    title="Hatigaon Waterloggin",
                    description="Waterlogging should open as a public issue page.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="Residents submitted field evidence.",
                )
            )
            db.commit()

        response = await self.client.get("/api/v1/issues/hatigaon-waterloggin")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["slug"], "hatigaon-waterloggin")
        self.assertEqual(body["title"], "Hatigaon Waterloggin")
        self.assertEqual(body["watcher_count"], 0)
        self.assertEqual(body["affected_count"], 0)
        self.assertEqual(body["creator_display_name"], "Crox user")
        self.assertFalse(body["creator_profile_is_public"])

    async def test_issue_request_creator_can_choose_public_byline(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "crox-citizen"
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

            issue_request = IssueRequest(
                creator_user_id=user.id,
                title="Public byline issue",
                description="The requester wants their profile shown publicly.",
                topic="water",
                scope="Locality",
                state="Assam",
                district="Guwahati",
                location="Hatigaon, Assam",
                latitude=26.1319,
                longitude=91.7862,
                evidence_note="",
                show_creator_name=True,
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        await self._upload_image_evidence(request_id)
        approve_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Enough detail."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_response = await self.client.get("/api/v1/issues/public-byline-issue")

        self.assertEqual(approve_response.status_code, 200)
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["creator_display_name"], "Crox Citizen")
        self.assertEqual(public_response.json()["creator_handle"], "crox-citizen")
        self.assertTrue(public_response.json()["creator_profile_is_public"])

    async def test_approved_issue_byline_edit_is_hidden_until_approved(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            user.username = "crox-citizen"
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.commit()

            issue_request = IssueRequest(
                creator_user_id=user.id,
                title="Private byline issue",
                description="The requester starts anonymous and changes later.",
                topic="education",
                scope="District",
                state="Assam",
                district="Barpeta",
                location="Barpeta, Assam",
                latitude=26.322,
                longitude=91.0063,
                evidence_note="",
                show_creator_name=False,
            )
            db.add(issue_request)
            db.commit()
            request_id = issue_request.id
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")
        await self._upload_image_evidence(request_id)
        await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Enough detail."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_before_edit = await self.client.get("/api/v1/issues/private-byline-issue")
        edit_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}",
            json={
                "title": "Private byline issue",
                "description": "The requester starts anonymous and changes later.",
                "topic": "education",
                "scope": "District",
                "location": "Barpeta, Assam",
                "latitude": 26.322,
                "longitude": 91.0063,
                "evidence_note": "",
                "show_creator_name": True,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_while_pending = await self.client.get("/api/v1/issues/private-byline-issue")
        approve_edit_response = await self.client.patch(
            f"/api/v1/issue-requests/{request_id}/review",
            json={"status": "approved", "review_reason": "Requester identity approved."},
            headers={"Authorization": "Bearer moderator"},
        )
        public_after_approval = await self.client.get("/api/v1/issues/private-byline-issue")

        self.assertEqual(public_before_edit.status_code, 200)
        self.assertEqual(public_before_edit.json()["creator_display_name"], "Crox user")
        self.assertEqual(edit_response.status_code, 200)
        self.assertEqual(edit_response.json()["pending_show_creator_name"], True)
        self.assertEqual(public_while_pending.status_code, 200)
        self.assertEqual(public_while_pending.json()["creator_display_name"], "Crox user")
        self.assertEqual(approve_edit_response.status_code, 200)
        self.assertEqual(public_after_approval.status_code, 200)
        self.assertEqual(
            public_after_approval.json()["creator_display_name"],
            "Crox Citizen",
        )
        self.assertTrue(public_after_approval.json()["creator_profile_is_public"])

    async def test_public_issue_comments_are_visible_by_default(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="public-comment-issue",
                    title="Public comment issue",
                    description="Approved issues should allow public comments by default.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        create_response = await self.client.post(
            "/api/v1/issues/public-comment-issue/comments",
            json={"body": "The same issue is affecting my lane too."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "public-comment-1",
            },
        )
        public_after_submission = await self.client.get(
            "/api/v1/issues/public-comment-issue"
        )
        public_list_after_submission = await self.client.get("/api/v1/issues")
        normal_queue_response = await self.client.get(
            "/api/v1/issues/comments/review-queue",
            headers={"Authorization": "Bearer valid-user"},
        )
        moderator_queue_response = await self.client.get(
            "/api/v1/issues/comments/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )
        comments_response = await self.client.get(
            "/api/v1/issues/public-comment-issue/comments"
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["status"], "visible")
        self.assertEqual(public_after_submission.status_code, 200)
        self.assertEqual(public_after_submission.json()["comment_count"], 1)
        self.assertEqual(
            public_after_submission.json()["comments"][0]["body"],
            "The same issue is affecting my lane too.",
        )
        listed_issue = next(
            issue
            for issue in public_list_after_submission.json()
            if issue["slug"] == "public-comment-issue"
        )
        self.assertEqual(listed_issue["comment_count"], 1)
        self.assertEqual(listed_issue["comments"][0]["body"], "The same issue is affecting my lane too.")
        self.assertEqual(normal_queue_response.status_code, 403)
        self.assertEqual(moderator_queue_response.status_code, 200)
        self.assertEqual(moderator_queue_response.json()["total"], 0)
        self.assertEqual(comments_response.status_code, 200)
        self.assertEqual(comments_response.json()[0]["body"], "The same issue is affecting my lane too.")

    async def test_personal_issue_blocks_public_comments_and_clips_by_default(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="personal-case-room",
                    title="Personal case room",
                    description="Personal issue should keep contribution controls restricted.",
                    topic="rights",
                    scope="District",
                    state="Assam",
                    district="Kamrup Metropolitan",
                    location="Guwahati, Assam",
                    evidence_note="",
                    ownership_mode=IssueOwnershipMode.PERSONAL_ISSUE,
                    comments_policy=IssueCommentPolicy.MODERATORS_ONLY,
                    evidence_policy=IssueEvidencePolicy.OWNER_ONLY,
                    clips_policy=IssueClipPolicy.DISABLED,
                    creator_identity_policy=IssueCreatorIdentityPolicy.HIDE_CREATOR_PUBLICLY,
                )
            )
            db.commit()
            self._grant_clip_upload_access(normal_user.id)

        comment_response = await self.client.post(
            "/api/v1/issues/personal-case-room/comments",
            json={"body": "I want to add a public comment here."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "personal-comment-1",
            },
        )
        clip_response = await self.client.post(
            "/api/v1/issues/personal-case-room/video-updates/upload-url",
            json={
                "file_name": "personal-case.mp4",
                "content_type": "video/mp4",
                "size_bytes": 1024,
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/issues/personal-case-room")

        self.assertEqual(comment_response.status_code, 403)
        self.assertIn("Only moderators", comment_response.json()["detail"])
        self.assertEqual(clip_response.status_code, 403)
        self.assertIn("disabled", clip_response.json()["detail"])
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["ownership_mode"], "personal_issue")
        self.assertFalse(public_response.json()["creator_profile_is_public"])

    async def test_moderator_can_update_issue_room_policy(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            moderator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            admin = UserRepository(db).create_clerk_user(
                clerk_user_id="user_admin",
                email="admin@example.com",
                display_name="Crox Admin",
                platform_role=PlatformRole.ADMIN,
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="policy-change-room",
                    title="Policy change room",
                    description="Moderators should be able to configure room policy.",
                    topic="water",
                    scope="District",
                    state="Assam",
                    district="Kamrup Metropolitan",
                    location="Guwahati, Assam",
                    evidence_note="",
                )
            )
            db.commit()
            moderator_id = moderator.id
            admin_id = admin.id
        self._assign_moderator_scope(moderator_id, admin_id, state="Assam")

        denied_response = await self.client.patch(
            "/api/v1/issues/moderation/policy-change-room/room-policy",
            json={
                "ownership_mode": "personal_issue",
                "comments_policy": "moderators_only",
                "evidence_policy": "owner_only",
                "clips_policy": "disabled",
                "creator_identity_policy": "hide_creator_publicly",
                "reason": "Protecting a personal case.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        update_response = await self.client.patch(
            "/api/v1/issues/moderation/policy-change-room/room-policy",
            json={
                "ownership_mode": "personal_issue",
                "comments_policy": "moderators_only",
                "evidence_policy": "owner_only",
                "clips_policy": "disabled",
                "creator_identity_policy": "hide_creator_publicly",
                "reason": "Protecting a personal case.",
            },
            headers={"Authorization": "Bearer moderator"},
        )

        self.assertEqual(denied_response.status_code, 403)
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["ownership_mode"], "personal_issue")
        self.assertEqual(update_response.json()["comments_policy"], "moderators_only")
        self.assertEqual(update_response.json()["evidence_policy"], "owner_only")
        self.assertEqual(update_response.json()["clips_policy"], "disabled")

    async def test_issue_comment_requires_an_idempotency_key(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="idempotent-comment-issue",
                    title="Idempotent comment issue",
                    description="Comment retries must be safe.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        response = await self.client.post(
            "/api/v1/issues/idempotent-comment-issue/comments",
            json={"body": "This request has no retry key."},
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 422)

    async def test_issue_comment_retry_replays_one_correlated_credit_entry(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="credit-retry-issue",
                    title="Credit retry issue",
                    description="A retry must not duplicate comments or credit entries.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="credit-retry-other-issue",
                    title="Other credit retry issue",
                    description="A global key cannot move between issues.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        headers = {
            "Authorization": "Bearer valid-user",
            "Idempotency-Key": "comment-retry-1",
        }
        payload = {"body": "  One normalized comment request.  "}
        first = await self.client.post(
            "/api/v1/issues/credit-retry-issue/comments",
            json=payload,
            headers=headers,
        )
        retry = await self.client.post(
            "/api/v1/issues/credit-retry-issue/comments",
            json={"body": "One normalized comment request."},
            headers=headers,
        )
        conflict = await self.client.post(
            "/api/v1/issues/credit-retry-issue/comments",
            json={"body": "A different request."},
            headers=headers,
        )
        issue_conflict = await self.client.post(
            "/api/v1/issues/credit-retry-other-issue/comments",
            json={"body": "One normalized comment request."},
            headers=headers,
        )
        parent_conflict = await self.client.post(
            "/api/v1/issues/credit-retry-issue/comments",
            json={
                "body": "One normalized comment request.",
                "parent_comment_id": first.json()["id"],
            },
            headers=headers,
        )
        with session_factory() as db:
            issue = db.scalar(select(Issue).where(Issue.slug == "credit-retry-issue"))
            assert issue is not None
            issue.status = IssueStatus.ARCHIVED
            db.commit()
        hidden_issue_retry = await self.client.post(
            "/api/v1/issues/credit-retry-issue/comments",
            json={"body": "One normalized comment request."},
            headers=headers,
        )
        history = await self.client.get(
            "/api/v1/participation/me/ledger?category=comment&limit=20",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(retry.status_code, 201)
        self.assertEqual(first.json()["id"], retry.json()["id"])
        self.assertEqual(first.headers["crox-credits-mode"], "observe")
        self.assertEqual(first.headers["crox-credits-charged-units"], "1000")
        self.assertEqual(first.headers["crox-credits-remaining-units"], "23000")
        self.assertEqual(first.headers["idempotency-replayed"], "false")
        self.assertEqual(retry.headers["idempotency-replayed"], "true")
        self.assertEqual(
            first.headers["crox-credits-correlation-id"],
            retry.headers["crox-credits-correlation-id"],
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(issue_conflict.status_code, 409)
        self.assertEqual(parent_conflict.status_code, 409)
        self.assertEqual(hidden_issue_retry.status_code, 201)
        self.assertEqual(hidden_issue_retry.json()["id"], first.json()["id"])
        self.assertEqual(len(self.rate_limiter.calls), 1)
        self.assertEqual(history.status_code, 200)
        consume_entries = [
            entry
            for entry in history.json()["items"]
            if entry["entry_type"] == "consume"
        ]
        self.assertEqual(len(consume_entries), 1)
        self.assertEqual(consume_entries[0]["amount_units"], -1000)
        self.assertEqual(consume_entries[0]["domain_reference_id"], first.json()["id"])

    async def test_observe_mode_records_zero_charge_when_comment_allowance_is_empty(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="observe-shortfall-issue",
                    title="Observe shortfall issue",
                    description="Observe mode must not block comments.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        responses = []
        for index in range(25):
            responses.append(
                await self.client.post(
                    "/api/v1/issues/observe-shortfall-issue/comments",
                    json={"body": f"Observe mode comment {index + 1}."},
                    headers={
                        "Authorization": "Bearer valid-user",
                        "Idempotency-Key": f"observe-shortfall-{index + 1}",
                    },
                )
            )
        history = await self.client.get(
            "/api/v1/participation/me/ledger?category=comment&limit=20",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertTrue(all(response.status_code == 201 for response in responses))
        self.assertEqual(responses[23].headers["crox-credits-remaining-units"], "0")
        self.assertEqual(responses[24].headers["crox-credits-mode"], "observe")
        self.assertEqual(responses[24].headers["crox-credits-charged-units"], "0")
        self.assertEqual(responses[24].headers["crox-credits-remaining-units"], "0")
        consume_entries = [
            entry
            for entry in history.json()["items"]
            if entry["entry_type"] == "consume"
        ]
        self.assertEqual(len(consume_entries), 20)
        self.assertEqual(consume_entries[0]["amount_units"], 0)
        self.assertEqual(consume_entries[0]["balance_after_units"], 0)

    async def test_enforce_mode_denies_without_creating_comment_or_ledger_entry(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="enforce-shortfall-issue",
                    title="Enforce shortfall issue",
                    description="Enforce mode must deny atomically.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        await self.client.get(
            "/api/v1/participation/me",
            headers={"Authorization": "Bearer valid-user"},
        )
        with session_factory() as db:
            account = db.scalar(select(ParticipationAccount))
            policy = db.scalar(
                select(ParticipationAllowancePolicy).where(
                    ParticipationAllowancePolicy.trust_level == TrustLevel.NEW,
                    ParticipationAllowancePolicy.action_category == ActionCategory.COMMENT,
                )
            )
            assert account is not None
            assert policy is not None
            account.base_balance_units = 0
            account.replenished_at = datetime.now(UTC) + timedelta(hours=1)
            policy.mode = AllowanceMode.ENFORCE
            db.commit()

        response = await self.client.post(
            "/api/v1/issues/enforce-shortfall-issue/comments",
            json={"body": "This comment must be denied."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "enforce-shortfall-1",
            },
        )
        public_issue = await self.client.get("/api/v1/issues/enforce-shortfall-issue")
        history = await self.client.get(
            "/api/v1/participation/me/ledger?category=comment&limit=20",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(public_issue.json()["comment_count"], 0)
        self.assertEqual(public_issue.json()["comments"], [])
        self.assertEqual(
            [entry["entry_type"] for entry in history.json()["items"]],
            ["opening"],
        )

    async def test_issue_comment_credit_limit_blocks_discussion_comment(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="comment-credit-issue",
                    title="Comment credit issue",
                    description="Discussion comments should respect account credit limits.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        self.rate_limiter.allowed = False
        self.rate_limiter.retry_after_seconds = 120

        blocked_response = await self.client.post(
            "/api/v1/issues/comment-credit-issue/comments",
            json={"body": "This should hit the comment credit limit."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "rate-limited-comment-1",
            },
        )
        public_response = await self.client.get("/api/v1/issues/comment-credit-issue")

        self.assertEqual(blocked_response.status_code, 429)
        self.assertEqual(
            blocked_response.json()["detail"],
            "Comment credit limit reached. Try again later.",
        )
        self.assertEqual(blocked_response.headers["retry-after"], "120")
        self.assertEqual(len(self.rate_limiter.calls), 1)
        self.assertTrue(
            str(self.rate_limiter.calls[0]["key"]).startswith(
                "discussion-comments:"
            )
        )
        self.assertEqual(self.rate_limiter.calls[0]["limit"], 30)
        self.assertEqual(self.rate_limiter.calls[0]["window_seconds"], 86400)
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["comment_count"], 0)
        self.assertEqual(public_response.json()["comments"], [])

    async def test_issue_comment_replies_are_limited_to_three_levels(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="reply-depth-issue",
                    title="Reply depth issue",
                    description="Discussion should allow replies but avoid infinite nesting.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        root_response = await self.client.post(
            "/api/v1/issues/reply-depth-issue/comments",
            json={"body": "Root comment"},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "reply-depth-root",
            },
        )
        reply_response = await self.client.post(
            "/api/v1/issues/reply-depth-issue/comments",
            json={
                "body": "First reply",
                "parent_comment_id": root_response.json()["id"],
            },
            headers={
                "Authorization": "Bearer other-user",
                "Idempotency-Key": "reply-depth-first",
            },
        )
        reply_to_reply_response = await self.client.post(
            "/api/v1/issues/reply-depth-issue/comments",
            json={
                "body": "Second level reply",
                "parent_comment_id": reply_response.json()["id"],
            },
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "reply-depth-second",
            },
        )
        blocked_response = await self.client.post(
            "/api/v1/issues/reply-depth-issue/comments",
            json={
                "body": "Too deep",
                "parent_comment_id": reply_to_reply_response.json()["id"],
            },
            headers={
                "Authorization": "Bearer other-user",
                "Idempotency-Key": "reply-depth-blocked",
            },
        )
        public_response = await self.client.get("/api/v1/issues/reply-depth-issue")

        self.assertEqual(root_response.status_code, 201)
        self.assertEqual(reply_response.status_code, 201)
        self.assertEqual(reply_to_reply_response.status_code, 201)
        self.assertEqual(root_response.headers["crox-credits-charged-units"], "1000")
        self.assertEqual(reply_response.headers["crox-credits-charged-units"], "1000")
        self.assertEqual(
            reply_to_reply_response.headers["crox-credits-charged-units"],
            "1000",
        )
        self.assertEqual(blocked_response.status_code, 400)
        self.assertEqual(
            blocked_response.json()["detail"],
            "Reply limit reached for this thread.",
        )
        self.assertEqual(public_response.status_code, 200)
        root_comment = public_response.json()["comments"][0]
        self.assertEqual(root_comment["body"], "Root comment")
        self.assertEqual(root_comment["replies"][0]["body"], "First reply")
        self.assertEqual(
            root_comment["replies"][0]["replies"][0]["body"],
            "Second level reply",
        )
        self.assertEqual(root_comment["replies"][0]["replies"][0]["replies"], [])

        comments_response = await self.client.get(
            "/api/v1/issues/reply-depth-issue/comments"
        )
        self.assertEqual(comments_response.status_code, 200)
        listed_root_comment = comments_response.json()[0]
        self.assertEqual(listed_root_comment["body"], "Root comment")
        self.assertEqual(listed_root_comment["replies"][0]["body"], "First reply")
        self.assertEqual(
            listed_root_comment["replies"][0]["replies"][0]["body"],
            "Second level reply",
        )
        self.assertEqual(listed_root_comment["replies"][0]["replies"][0]["replies"], [])

    async def test_user_can_delete_own_comment_with_replies_preserved(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="delete-comment-issue",
                    title="Delete comment issue",
                    description="Discussion authors should be able to remove their own text.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        root_response = await self.client.post(
            "/api/v1/issues/delete-comment-issue/comments",
            json={"body": "I want to remove this later."},
            headers={
                "Authorization": "Bearer valid-user",
                "Idempotency-Key": "delete-comment-root",
            },
        )
        reply_response = await self.client.post(
            "/api/v1/issues/delete-comment-issue/comments",
            json={
                "body": "This reply should stay understandable.",
                "parent_comment_id": root_response.json()["id"],
            },
            headers={
                "Authorization": "Bearer other-user",
                "Idempotency-Key": "delete-comment-reply",
            },
        )
        forbidden_response = await self.client.delete(
            f"/api/v1/issues/comments/{root_response.json()['id']}",
            headers={"Authorization": "Bearer other-user"},
        )
        delete_response = await self.client.delete(
            f"/api/v1/issues/comments/{root_response.json()['id']}",
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/issues/delete-comment-issue")
        comments_response = await self.client.get(
            "/api/v1/issues/delete-comment-issue/comments"
        )

        self.assertEqual(root_response.status_code, 201)
        self.assertEqual(reply_response.status_code, 201)
        self.assertEqual(forbidden_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 200)
        self.assertEqual(delete_response.json()["status"], "deleted")
        self.assertEqual(delete_response.json()["body"], "This comment was deleted.")
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["comment_count"], 1)
        root_comment = public_response.json()["comments"][0]
        self.assertEqual(root_comment["status"], "deleted")
        self.assertEqual(root_comment["body"], "This comment was deleted.")
        self.assertEqual(
            root_comment["replies"][0]["body"],
            "This reply should stay understandable.",
        )
        self.assertEqual(comments_response.status_code, 200)
        self.assertEqual(comments_response.json()[0]["status"], "deleted")

        with session_factory() as db:
            audit_event = db.scalar(
                select(AuditLog).where(AuditLog.event_type == "issue_comment.deleted")
            )
        self.assertIsNotNone(audit_event)

    async def test_issue_detail_includes_public_activity_timeline(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            other_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            reviewer = UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            created_at = datetime(2026, 8, 30, 8, 0, tzinfo=UTC)
            issue_request = IssueRequest(
                creator_user_id=creator.id,
                title="Public activity issue",
                description="Public activity should show verified room events only.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
                status=IssueRequestStatus.APPROVED,
                created_at=created_at,
            )
            db.add(issue_request)
            db.flush()
            issue = Issue(
                source_issue_request_id=issue_request.id,
                creator_user_id=creator.id,
                approved_by_user_id=reviewer.id,
                slug="public-activity-issue",
                title="Public activity issue",
                description="Public activity should show verified room events only.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
                watcher_count=1,
                affected_count=1,
                created_at=created_at,
            )
            db.add(issue)
            db.flush()
            db.add_all(
                [
                    IssueRequestAttachment(
                        issue_request_id=issue_request.id,
                        uploader_user_id=creator.id,
                        attachment_type=IssueRequestAttachmentType.IMAGE,
                        file_name="verified-photo.jpg",
                        content_type="image/jpeg",
                        size_bytes=2048,
                        storage_key="issue-requests/verified-photo.jpg",
                        status=IssueRequestAttachmentStatus.APPROVED,
                        visibility=IssueRequestAttachmentVisibility.PUBLIC,
                        reviewed_by_user_id=reviewer.id,
                        reviewed_at=created_at + timedelta(minutes=10),
                        created_at=created_at + timedelta(minutes=5),
                    ),
                    IssueRequestAttachment(
                        issue_request_id=issue_request.id,
                        uploader_user_id=creator.id,
                        attachment_type=IssueRequestAttachmentType.IMAGE,
                        file_name="pending-photo.jpg",
                        content_type="image/jpeg",
                        size_bytes=2048,
                        storage_key="issue-requests/pending-photo.jpg",
                        status=IssueRequestAttachmentStatus.PENDING_REVIEW,
                        created_at=created_at + timedelta(minutes=20),
                    ),
                    IssueComment(
                        issue_id=issue.id,
                        author_user_id=other_user.id,
                        body="This comment has been reviewed.",
                        status=IssueCommentStatus.VISIBLE,
                        reviewed_by_user_id=reviewer.id,
                        reviewed_at=created_at + timedelta(minutes=30),
                        created_at=created_at + timedelta(minutes=25),
                    ),
                    IssueComment(
                        issue_id=issue.id,
                        author_user_id=creator.id,
                        body="This pending comment should not be public.",
                        status=IssueCommentStatus.PENDING_REVIEW,
                        created_at=created_at + timedelta(minutes=40),
                    ),
                    IssueRoomWatch(
                        issue_id=issue.id,
                        user_id=other_user.id,
                        created_at=created_at + timedelta(minutes=45),
                    ),
                    IssueRoomAffectedMarker(
                        issue_id=issue.id,
                        user_id=other_user.id,
                        created_at=created_at + timedelta(minutes=50),
                    ),
                ]
            )
            db.commit()

        response = await self.client.get("/api/v1/issues/public-activity-issue")

        self.assertEqual(response.status_code, 200)
        activity_items = response.json()["activity_items"]
        self.assertEqual(
            [item["event_type"] for item in activity_items],
            [
                "affected_marked",
                "watch_added",
                "comment_approved",
                "evidence_approved",
                "room_opened",
            ],
        )
        self.assertEqual(activity_items[2]["actor_display_name"], "Other Citizen")
        self.assertEqual(activity_items[3]["subject"], "verified-photo.jpg")
        self.assertNotIn("pending-photo.jpg", json.dumps(activity_items))
        self.assertNotIn("pending comment", json.dumps(activity_items))

    async def test_issue_challenges_are_hidden_until_moderator_acceptance(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            UserRepository(db).create_clerk_user(
                clerk_user_id="user_mod",
                email="mod@example.com",
                display_name="Crox Moderator",
                platform_role=PlatformRole.SUPER_MODERATOR,
            )
            db.add(
                Issue(
                    creator_user_id=creator.id,
                    slug="challengeable-issue",
                    title="Challengeable issue",
                    description="Approved issues can be challenged with reviewed evidence.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        create_response = await self.client.post(
            "/api/v1/issues/challengeable-issue/challenges",
            json={
                "reason": "possible duplicate",
                "details": "This looks like the same lane reported in another public room.",
                "evidence_note": "Existing room link and ward number match.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        public_while_pending = await self.client.get(
            "/api/v1/issues/challengeable-issue"
        )
        public_challenges_while_pending = await self.client.get(
            "/api/v1/issues/challengeable-issue/challenges"
        )
        normal_queue_response = await self.client.get(
            "/api/v1/issues/challenges/review-queue",
            headers={"Authorization": "Bearer valid-user"},
        )
        moderator_queue_response = await self.client.get(
            "/api/v1/issues/challenges/review-queue",
            headers={"Authorization": "Bearer moderator"},
        )
        challenge_id = create_response.json()["id"]
        accept_response = await self.client.patch(
            f"/api/v1/issues/challenges/{challenge_id}/review",
            json={
                "status": "accepted",
                "review_reason": "Useful duplicate check for moderators.",
            },
            headers={"Authorization": "Bearer moderator"},
        )
        public_after_acceptance = await self.client.get(
            "/api/v1/issues/challengeable-issue"
        )
        public_challenges_after_acceptance = await self.client.get(
            "/api/v1/issues/challengeable-issue/challenges"
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["status"], "pending_review")
        self.assertEqual(public_while_pending.status_code, 200)
        self.assertEqual(public_while_pending.json()["challenge_count"], 0)
        self.assertEqual(public_while_pending.json()["challenges"], [])
        self.assertEqual(public_challenges_while_pending.status_code, 200)
        self.assertEqual(public_challenges_while_pending.json(), [])
        self.assertEqual(normal_queue_response.status_code, 403)
        self.assertEqual(moderator_queue_response.status_code, 200)
        self.assertEqual(moderator_queue_response.json()["total"], 1)
        self.assertEqual(accept_response.status_code, 200)
        self.assertEqual(accept_response.json()["status"], "accepted")
        self.assertEqual(public_after_acceptance.status_code, 200)
        self.assertEqual(public_after_acceptance.json()["challenge_count"], 1)
        self.assertEqual(
            public_after_acceptance.json()["challenges"][0]["reason"],
            "possible duplicate",
        )
        self.assertEqual(public_challenges_after_acceptance.status_code, 200)
        self.assertEqual(len(public_challenges_after_acceptance.json()), 1)
        self.assertIn(
            "challenge_accepted",
            [
                item["event_type"]
                for item in public_after_acceptance.json()["activity_items"]
            ],
        )

    async def test_user_can_support_visible_comment_once(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            other_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_other",
                email="other@example.com",
                display_name="Other Citizen",
            )
            issue = Issue(
                creator_user_id=creator.id,
                slug="comment-support-issue",
                title="Comment support issue",
                description="Visible comments can be supported by signed-in users.",
                topic="water",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            db.add(issue)
            db.flush()
            visible_comment = IssueComment(
                issue_id=issue.id,
                author_user_id=other_user.id,
                body="This reviewed comment adds local context.",
                status=IssueCommentStatus.VISIBLE,
            )
            pending_comment = IssueComment(
                issue_id=issue.id,
                author_user_id=other_user.id,
                body="This pending comment is not public yet.",
                status=IssueCommentStatus.PENDING_REVIEW,
            )
            db.add_all([visible_comment, pending_comment])
            db.commit()
            visible_comment_id = visible_comment.id
            pending_comment_id = pending_comment.id

        support_response = await self.client.post(
            f"/api/v1/issues/comments/{visible_comment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        repeat_support_response = await self.client.post(
            f"/api/v1/issues/comments/{visible_comment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        pending_support_response = await self.client.post(
            f"/api/v1/issues/comments/{pending_comment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/issues/comment-support-issue")
        unsupport_response = await self.client.delete(
            f"/api/v1/issues/comments/{visible_comment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(support_response.status_code, 200)
        self.assertEqual(support_response.json()["support_count"], 1)
        self.assertEqual(repeat_support_response.status_code, 200)
        self.assertEqual(repeat_support_response.json()["support_count"], 1)
        self.assertEqual(pending_support_response.status_code, 404)
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["comments"][0]["support_count"], 1)
        self.assertEqual(unsupport_response.status_code, 200)
        self.assertEqual(unsupport_response.json()["support_count"], 0)

    async def test_user_can_support_approved_evidence_once(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            creator = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            issue_request = IssueRequest(
                creator_user_id=creator.id,
                title="Evidence support issue",
                description="Approved evidence can be supported by signed-in users.",
                topic="roads",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
                status=IssueRequestStatus.APPROVED,
            )
            db.add(issue_request)
            db.flush()
            issue = Issue(
                source_issue_request_id=issue_request.id,
                creator_user_id=creator.id,
                slug="evidence-support-issue",
                title="Evidence support issue",
                description="Approved evidence can be supported by signed-in users.",
                topic="roads",
                scope="Locality",
                location="Hatigaon, Assam",
                evidence_note="",
            )
            approved_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=creator.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="approved-road.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key="issue-requests/approved-road.jpg",
                status=IssueRequestAttachmentStatus.APPROVED,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            )
            pending_attachment = IssueRequestAttachment(
                issue_request_id=issue_request.id,
                uploader_user_id=creator.id,
                attachment_type=IssueRequestAttachmentType.IMAGE,
                file_name="pending-road.jpg",
                content_type="image/jpeg",
                size_bytes=2048,
                storage_key="issue-requests/pending-road.jpg",
                status=IssueRequestAttachmentStatus.PENDING_REVIEW,
            )
            db.add_all([issue, approved_attachment, pending_attachment])
            db.commit()
            approved_attachment_id = approved_attachment.id
            pending_attachment_id = pending_attachment.id

        support_response = await self.client.post(
            f"/api/v1/issues/evidence/{approved_attachment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        repeat_support_response = await self.client.post(
            f"/api/v1/issues/evidence/{approved_attachment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        pending_support_response = await self.client.post(
            f"/api/v1/issues/evidence/{pending_attachment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )
        public_response = await self.client.get("/api/v1/issues/evidence-support-issue")
        unsupport_response = await self.client.delete(
            f"/api/v1/issues/evidence/{approved_attachment_id}/support",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(support_response.status_code, 200)
        self.assertEqual(support_response.json()["support_count"], 1)
        self.assertEqual(repeat_support_response.status_code, 200)
        self.assertEqual(repeat_support_response.json()["support_count"], 1)
        self.assertEqual(pending_support_response.status_code, 404)
        self.assertEqual(public_response.status_code, 200)
        self.assertEqual(public_response.json()["evidence_files"][0]["support_count"], 1)
        self.assertEqual(unsupport_response.status_code, 200)
        self.assertEqual(unsupport_response.json()["support_count"], 0)

    async def test_issue_room_interactions_require_authentication(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="public-room",
                    title="Public room",
                    description="Public issue room.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        for method, path in [
            ("GET", "/api/v1/issues/public-room/engagement"),
            ("GET", "/api/v1/issues/public-room/signals"),
            ("POST", "/api/v1/issues/public-room/signals"),
            ("POST", "/api/v1/issues/public-room/watch"),
            ("DELETE", "/api/v1/issues/public-room/watch"),
            ("POST", "/api/v1/issues/public-room/affected"),
            ("DELETE", "/api/v1/issues/public-room/affected"),
        ]:
            response = await self.client.request(method, path)
            self.assertEqual(response.status_code, 401)

    async def test_user_can_watch_and_unwatch_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="watchable-room",
                    title="Watchable room",
                    description="Users can subscribe to updates.",
                    topic="water",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        watch_response = await self.client.post(
            "/api/v1/issues/watchable-room/watch",
            headers={"Authorization": "Bearer valid-user"},
        )
        repeat_response = await self.client.post(
            "/api/v1/issues/watchable-room/watch",
            headers={"Authorization": "Bearer valid-user"},
        )
        engagement_response = await self.client.get(
            "/api/v1/issues/watchable-room/engagement",
            headers={"Authorization": "Bearer valid-user"},
        )
        unwatch_response = await self.client.delete(
            "/api/v1/issues/watchable-room/watch",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(watch_response.status_code, 200)
        self.assertEqual(watch_response.json()["watcher_count"], 1)
        self.assertEqual(repeat_response.status_code, 200)
        self.assertEqual(repeat_response.json()["watcher_count"], 1)
        self.assertEqual(engagement_response.status_code, 200)
        self.assertTrue(engagement_response.json()["is_watching"])
        self.assertEqual(unwatch_response.status_code, 200)
        self.assertEqual(unwatch_response.json()["watcher_count"], 0)

    async def test_user_can_mark_and_unmark_affected_issue_room(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="affected-room",
                    title="Affected room",
                    description="Users can mark themselves affected.",
                    topic="roads",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                )
            )
            db.commit()

        mark_response = await self.client.post(
            "/api/v1/issues/affected-room/affected",
            headers={"Authorization": "Bearer valid-user"},
        )
        repeat_response = await self.client.post(
            "/api/v1/issues/affected-room/affected",
            headers={"Authorization": "Bearer valid-user"},
        )
        engagement_response = await self.client.get(
            "/api/v1/issues/affected-room/engagement",
            headers={"Authorization": "Bearer valid-user"},
        )
        unmark_response = await self.client.delete(
            "/api/v1/issues/affected-room/affected",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(mark_response.status_code, 200)
        self.assertEqual(mark_response.json()["affected_count"], 1)
        self.assertEqual(repeat_response.status_code, 200)
        self.assertEqual(repeat_response.json()["affected_count"], 1)
        self.assertEqual(engagement_response.status_code, 200)
        self.assertTrue(engagement_response.json()["is_affected"])
        self.assertEqual(unmark_response.status_code, 200)
        self.assertEqual(unmark_response.json()["affected_count"], 0)

    async def test_user_can_add_and_update_issue_signal_during_window(self) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            normal_user.username = "citizen-one"
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="signal-room",
                    title="Signal room",
                    description="Users can add community signals.",
                    topic="roads",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                    signal_window_ends_at=datetime.now(UTC) + timedelta(hours=1),
                )
            )
            db.commit()

        create_response = await self.client.post(
            "/api/v1/issues/signal-room/signals",
            json={
                "signal_type": "saw_locally",
                "message": "I passed this road this morning.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        update_response = await self.client.post(
            "/api/v1/issues/signal-room/signals",
            json={
                "signal_type": "needs_more_evidence",
                "message": "Needs a clearer photo of the exact road.",
            },
            headers={"Authorization": "Bearer valid-user"},
        )
        summary_response = await self.client.get(
            "/api/v1/issues/signal-room/signals",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(create_response.status_code, 201)
        self.assertEqual(create_response.json()["signal_type"], "saw_locally")
        self.assertEqual(update_response.status_code, 201)
        self.assertEqual(update_response.json()["id"], create_response.json()["id"])
        self.assertEqual(update_response.json()["signal_type"], "needs_more_evidence")
        self.assertEqual(summary_response.status_code, 200)
        body = summary_response.json()
        self.assertTrue(body["is_window_open"])
        self.assertEqual(body["counts"]["saw_locally"], 0)
        self.assertEqual(body["counts"]["needs_more_evidence"], 1)
        self.assertEqual(body["my_signal"]["signal_type"], "needs_more_evidence")
        self.assertEqual(body["recent_signals"][0]["user_display_name"], "Crox Citizen")
        self.assertEqual(body["recent_signals"][0]["user_handle"], "citizen-one")

    async def test_issue_signal_window_blocks_signals_but_not_affected_marker(
        self,
    ) -> None:
        session_factory = self.app.state.db_session_factory
        with session_factory() as db:
            normal_user = UserRepository(db).create_clerk_user(
                clerk_user_id="user_123",
                email="citizen@example.com",
                display_name="Crox Citizen",
            )
            db.add(
                Issue(
                    creator_user_id=normal_user.id,
                    slug="closed-signal-room",
                    title="Closed signal room",
                    description="Community signal window has ended.",
                    topic="roads",
                    scope="Locality",
                    location="Hatigaon, Assam",
                    evidence_note="",
                    signal_window_ends_at=datetime.now(UTC) - timedelta(minutes=1),
                )
            )
            db.commit()

        signal_response = await self.client.post(
            "/api/v1/issues/closed-signal-room/signals",
            json={"signal_type": "might_be_false", "message": "Needs checking."},
            headers={"Authorization": "Bearer valid-user"},
        )
        affected_response = await self.client.post(
            "/api/v1/issues/closed-signal-room/affected",
            headers={"Authorization": "Bearer valid-user"},
        )
        summary_response = await self.client.get(
            "/api/v1/issues/closed-signal-room/signals",
            headers={"Authorization": "Bearer valid-user"},
        )

        self.assertEqual(signal_response.status_code, 403)
        self.assertEqual(
            signal_response.json()["detail"], "Community signal window has ended."
        )
        self.assertEqual(affected_response.status_code, 200)
        self.assertEqual(affected_response.json()["affected_count"], 1)
        self.assertEqual(summary_response.status_code, 200)
        self.assertFalse(summary_response.json()["is_window_open"])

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
                platform_role=PlatformRole.SUPER_MODERATOR,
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
            headers={"Authorization": "Bearer bootstrap-admin"},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
