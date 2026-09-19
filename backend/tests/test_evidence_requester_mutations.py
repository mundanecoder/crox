import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from crox.authz.context import ActorContext
from crox.core.database import create_all_for_tests
from crox.issue_requests.evidence_transitions import EvidenceLifecycleEventDraft
from crox.issue_requests.models import (
    IssueRequest,
    IssueRequestAttachment,
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    IssueRequestStorageCleanupStatus,
    IssueRequestEvidenceReasonCode,
    IssueRequestEvidenceType,
    IssueRequestStatus,
    IssueRequestTombstoneReason,
)
from crox.issue_requests.repository import IssueRequestRepository
from crox.issue_requests.schemas import (
    IssueRequestAttachmentForceRemove,
    IssueRequestAttachmentHide,
    IssueRequestAttachmentRemovalApproval,
    IssueRequestAttachmentRemovalDenial,
    IssueRequestAttachmentRemovalRequest,
    IssueRequestAttachmentReplacementCreate,
    IssueRequestAttachmentRequesterResponse,
    IssueRequestAttachmentRestore,
    IssueRequestAttachmentReview,
    IssueRequestAttachmentUpdate,
    IssueRequestAttachmentUploadCreate,
)
from crox.issue_requests.service import IssueRequestService
from crox.moderators.models import ModeratorAction, ModeratorAssignment
from crox.users.models import PlatformRole, User


class EvidenceRequesterMutationTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "requester-evidence.db"
        self.engine = create_engine(f"sqlite:///{db_path}")
        create_all_for_tests(self.engine)
        self.db = Session(self.engine)
        self.user = User(
            clerk_user_id="user_1",
            email="user@example.com",
            platform_role=PlatformRole.NORMAL_USER.value,
        )
        self.other_user = User(
            clerk_user_id="user_2",
            email="other@example.com",
            platform_role=PlatformRole.NORMAL_USER.value,
        )
        self.moderator = User(
            clerk_user_id="moderator_1",
            email="moderator@example.com",
            platform_role=PlatformRole.MODERATOR.value,
        )
        self.super_moderator = User(
            clerk_user_id="super_1",
            email="super@example.com",
            platform_role=PlatformRole.SUPER_MODERATOR.value,
        )
        self.admin = User(
            clerk_user_id="admin_1",
            email="admin@example.com",
            platform_role=PlatformRole.ADMIN.value,
        )
        self.super_admin = User(
            clerk_user_id="super_admin_1",
            email="super-admin@example.com",
            platform_role=PlatformRole.SUPER_ADMIN.value,
        )
        self.db.add_all(
            [
                self.user,
                self.other_user,
                self.moderator,
                self.super_moderator,
                self.admin,
                self.super_admin,
            ]
        )
        self.db.flush()
        self.issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Requester evidence issue",
            description="Evidence can be changed before review.",
            topic="roads",
            scope="Locality",
            state="Assam",
            district="Kamrup Metro",
            location="Hatigaon, Assam",
            evidence_note="",
        )
        self.db.add(self.issue_request)
        self.db.flush()
        self.repository = IssueRequestRepository(self.db)
        self.service = IssueRequestService(self.db)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()
        self._tmpdir.cleanup()

    def test_owner_can_update_pending_evidence_type_and_event_metadata(self) -> None:
        attachment = self._create_attachment(evidence_type=IssueRequestEvidenceType.PHOTO)

        updated = self.service.update_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
            payload=IssueRequestAttachmentUpdate(
                evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
            ),
        )

        self.assertEqual(updated.evidence_type, IssueRequestEvidenceType.OFFICIAL_DOCUMENT)
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.PRIVATE)

        events = self.repository.list_attachment_events(attachment_id=attachment.id)
        self.assertEqual(events[-1].event_type, IssueRequestAttachmentEventType.EVIDENCE_TYPE_UPDATED)
        self.assertEqual(
            events[-1].metadata_json,
            {
                "old_evidence_type": "photo",
                "new_evidence_type": "official_document",
            },
        )

    def test_update_payload_rejects_client_controlled_lifecycle_fields(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentUpdate(
                evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
                status=IssueRequestAttachmentStatus.APPROVED.value,
                visibility=IssueRequestAttachmentVisibility.PUBLIC.value,
            )

    def test_other_user_cannot_update_pending_evidence_type(self) -> None:
        attachment = self._create_attachment()

        with self.assertRaises(HTTPException) as exc:
            self.service.update_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.other_user),
                payload=IssueRequestAttachmentUpdate(
                    evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
                ),
            )

        self.assertEqual(exc.exception.status_code, 403)

    def test_owner_cannot_update_approved_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.update_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
                payload=IssueRequestAttachmentUpdate(
                    evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
                ),
            )

        self.assertEqual(exc.exception.status_code, 409)

    def test_owner_can_cancel_pending_evidence_without_deleting_storage(self) -> None:
        attachment = self._create_attachment()
        storage_key = attachment.storage_key

        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        cancelled = self.db.get(IssueRequestAttachment, attachment.id)
        assert cancelled is not None
        self.assertEqual(cancelled.status, IssueRequestAttachmentStatus.CANCELLED)
        self.assertEqual(cancelled.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(cancelled.storage_key, storage_key)

        events = self.repository.list_attachment_events(attachment_id=attachment.id)
        self.assertEqual(
            events[-1].event_type,
            IssueRequestAttachmentEventType.EVIDENCE_DELETED_BEFORE_REVIEW,
        )
        self.assertEqual(events[-1].from_status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(events[-1].to_status, IssueRequestAttachmentStatus.CANCELLED)
        self.assertEqual(events[-1].from_visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertEqual(events[-1].to_visibility, IssueRequestAttachmentVisibility.HIDDEN)

    def test_cancelled_evidence_is_excluded_from_active_attachment_list(self) -> None:
        attachment = self._create_attachment()
        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        attachments = self.repository.list_attachments(self.issue_request.id)

        self.assertEqual(attachments, [])

    def test_cancelled_evidence_cannot_get_download_url(self) -> None:
        attachment = self._create_attachment()
        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.create_attachment_download_url(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
                storage_signer=_FakeStorageSigner(),
            )

        self.assertEqual(exc.exception.status_code, 404)

    def test_owner_download_rules_follow_evidence_lifecycle_state(self) -> None:
        allowed_cases = [
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
        ]
        for attachment_status, visibility in allowed_cases:
            with self.subTest(status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"download-{attachment_status.value}",
                )

                download_url = self.service.create_attachment_download_url(
                    issue_request_id=self.issue_request.id,
                    attachment_id=attachment.id,
                    actor=self._actor(self.user),
                    storage_signer=_FakeStorageSigner(),
                )

                self.assertIn(attachment.storage_key, download_url)

    def test_normal_download_denies_hidden_and_removed_evidence(self) -> None:
        blocked_cases = [
            (IssueRequestAttachmentStatus.HIDDEN, IssueRequestAttachmentVisibility.HIDDEN),
            (IssueRequestAttachmentStatus.REMOVED, IssueRequestAttachmentVisibility.HIDDEN),
        ]
        for attachment_status, visibility in blocked_cases:
            with self.subTest(status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"blocked-download-{attachment_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.create_attachment_download_url(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.user),
                        storage_signer=_FakeStorageSigner(),
                    )

                self.assertEqual(exc.exception.status_code, 404)

    def test_other_user_cannot_download_private_pending_evidence(self) -> None:
        attachment = self._create_attachment()

        with self.assertRaises(HTTPException) as exc:
            self.service.create_attachment_download_url(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.other_user),
                storage_signer=_FakeStorageSigner(),
            )

        self.assertEqual(exc.exception.status_code, 403)

    def test_other_user_cannot_download_private_rejected_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="other-rejected-download",
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.create_attachment_download_url(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.other_user),
                storage_signer=_FakeStorageSigner(),
            )

        self.assertEqual(exc.exception.status_code, 403)

    def test_cancelled_evidence_cannot_be_cancelled_again(self) -> None:
        attachment = self._create_attachment()
        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.cancel_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
            )

        self.assertEqual(exc.exception.status_code, 409)

    def test_cancelled_evidence_cannot_be_edited(self) -> None:
        attachment = self._create_attachment()
        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.update_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
                payload=IssueRequestAttachmentUpdate(
                    evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
                ),
            )

        self.assertEqual(exc.exception.status_code, 409)

    def test_owner_cannot_cancel_approved_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.cancel_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
            )

        self.assertEqual(exc.exception.status_code, 409)

    def test_other_user_cannot_cancel_pending_evidence(self) -> None:
        attachment = self._create_attachment()

        with self.assertRaises(HTTPException) as exc:
            self.service.cancel_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.other_user),
            )

        self.assertEqual(exc.exception.status_code, 403)

    def test_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment()
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()

        with self.assertRaises(HTTPException) as exc:
            self.service.cancel_attachment_for_actor(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
            )

        self.assertEqual(exc.exception.status_code, 404)

    def test_cancelled_evidence_is_not_counted_as_pending_review(self) -> None:
        attachment = self._create_attachment()
        self.service.cancel_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
        )

        self.assertFalse(
            self.repository.has_submitted_attachments(self.issue_request.id)
        )
        self.assertEqual(
            self.db.scalar(
                select(IssueRequestAttachment.id).where(
                    IssueRequestAttachment.issue_request_id == self.issue_request.id,
                    IssueRequestAttachment.status
                    == IssueRequestAttachmentStatus.PENDING_REVIEW,
                )
            ),
            None,
        )

    def test_owner_can_replace_rejected_evidence_with_new_pending_record(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="parent-rejected",
        )
        parent.review_reason = "The file is not readable."
        self.db.add(parent)
        self.db.flush()

        replacement = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="replacement"),
        )

        self.assertNotEqual(replacement.id, parent.id)
        self.assertNotEqual(replacement.storage_key, parent.storage_key)
        self.assertEqual(replacement.replaces_evidence_id, parent.id)
        self.assertEqual(replacement.status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(replacement.visibility, IssueRequestAttachmentVisibility.PRIVATE)

        preserved_parent = self.db.get(IssueRequestAttachment, parent.id)
        assert preserved_parent is not None
        self.assertEqual(preserved_parent.status, IssueRequestAttachmentStatus.REJECTED)
        self.assertEqual(preserved_parent.visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertEqual(preserved_parent.review_reason, "The file is not readable.")

        events = self.repository.list_attachment_events(attachment_id=replacement.id)
        self.assertEqual(
            events[-1].event_type,
            IssueRequestAttachmentEventType.EVIDENCE_REPLACEMENT_CREATED,
        )
        self.assertEqual(events[-1].metadata_json, {"replaces_evidence_id": parent.id})
        self.assertEqual(events[-1].evidence_id, replacement.id)

        response = IssueRequestAttachmentRequesterResponse.model_validate(replacement)
        self.assertEqual(response.replaces_evidence_id, parent.id)

        attachments = self.repository.list_attachments(self.issue_request.id)
        self.assertEqual({item.id for item in attachments}, {parent.id, replacement.id})

    def test_multiple_replacements_can_reference_same_rejected_parent(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="multi-parent",
        )

        first = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="replacement-one"),
        )
        second = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="replacement-two"),
        )

        self.assertNotEqual(first.id, second.id)
        self.assertEqual(first.replaces_evidence_id, parent.id)
        self.assertEqual(second.replaces_evidence_id, parent.id)

    def test_replacement_chain_uses_immediate_rejected_parent(self) -> None:
        first_parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="chain-parent",
        )
        second_parent = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=first_parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="chain-second"),
        )
        second_parent.status = IssueRequestAttachmentStatus.REJECTED
        second_parent.visibility = IssueRequestAttachmentVisibility.PRIVATE
        self.db.add(second_parent)
        self.db.flush()

        third = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=second_parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="chain-third"),
        )

        self.assertEqual(second_parent.replaces_evidence_id, first_parent.id)
        self.assertEqual(third.replaces_evidence_id, second_parent.id)

    def test_duplicate_candidates_exclude_tombstoned_requests(self) -> None:
        candidate = IssueRequest(
            creator_user_id=self.user.id,
            title="Duplicate candidate",
            description="A tombstoned request must not appear as a duplicate candidate.",
            topic=self.issue_request.topic,
            scope=self.issue_request.scope,
            location="Hatigaon, Assam",
            evidence_note="",
            duplicate_filter_bits="11110000",
        )
        active_candidate = IssueRequest(
            creator_user_id=self.user.id,
            title="Active duplicate candidate",
            description="An active request can still appear as a duplicate candidate.",
            topic=self.issue_request.topic,
            scope=self.issue_request.scope,
            location="Hatigaon, Assam",
            evidence_note="",
            duplicate_filter_bits="00001111",
        )
        self.db.add_all([candidate, active_candidate])
        self.db.flush()

        self.repository.tombstone_request(
            issue_request=candidate,
            actor_user_id=self.user.id,
            actor_role=PlatformRole.NORMAL_USER.value,
            reason=IssueRequestTombstoneReason.REQUESTER_DELETED,
            tombstoned_at=datetime.now(UTC),
        )

        candidates = self.repository.list_duplicate_candidates(
            topic=self.issue_request.topic,
            scope=self.issue_request.scope,
        )

        self.assertNotIn(candidate.id, {item.id for item in candidates})
        self.assertIn(active_candidate.id, {item.id for item in candidates})

    def test_replacement_requires_original_uploader(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="owner-parent",
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.replace_rejected_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=parent.id,
                actor=self._actor(self.other_user),
                payload=self._replacement_payload(storage_suffix="other-replacement"),
            )

        self.assertEqual(exc.exception.status_code, 403)

    def test_replacement_requires_rejected_private_parent(self) -> None:
        for parent_status, parent_visibility in [
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
        ]:
            with self.subTest(parent_status=parent_status):
                parent = self._create_attachment(
                    status=parent_status,
                    visibility=parent_visibility,
                    storage_suffix=f"blocked-{parent_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.replace_rejected_attachment_for_actor(
                        issue_request_id=self.issue_request.id,
                        attachment_id=parent.id,
                        actor=self._actor(self.user),
                        payload=self._replacement_payload(
                            storage_suffix=f"blocked-replacement-{parent_status.value}",
                        ),
                    )

                self.assertEqual(exc.exception.status_code, 409)

    def test_replacement_requires_new_storage_key_in_same_request_scope(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="storage-parent",
        )

        with self.assertRaises(HTTPException) as same_key_exc:
            self.service.replace_rejected_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=parent.id,
                actor=self._actor(self.user),
                payload=self._replacement_payload(storage_key=parent.storage_key),
            )
        self.assertEqual(same_key_exc.exception.status_code, 400)

        with self.assertRaises(HTTPException) as wrong_scope_exc:
            self.service.replace_rejected_attachment_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=parent.id,
                actor=self._actor(self.user),
                payload=self._replacement_payload(
                    storage_key="issue-requests/other-request/replacement.jpg",
                ),
            )
        self.assertEqual(wrong_scope_exc.exception.status_code, 400)

    def test_replacement_attachment_id_outside_issue_request_is_not_found(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="outside-parent",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()

        with self.assertRaises(HTTPException) as exc:
            self.service.replace_rejected_attachment_for_actor(
                issue_request_id=other_issue_request.id,
                attachment_id=parent.id,
                actor=self._actor(self.user),
                payload=IssueRequestAttachmentReplacementCreate(
                    evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
                    file_name="replacement.pdf",
                    content_type="application/pdf",
                    size_bytes=200,
                    storage_key=f"issue-requests/{other_issue_request.id}/replacement.pdf",
                ),
            )

        self.assertEqual(exc.exception.status_code, 404)

    def test_replacement_blocks_closed_request_statuses(self) -> None:
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="closed-parent",
        )

        for request_status in [
            IssueRequestStatus.REJECTED,
            IssueRequestStatus.DUPLICATE_REDIRECTED,
        ]:
            with self.subTest(request_status=request_status):
                self.issue_request.status = request_status
                self.db.add(self.issue_request)
                self.db.flush()

                with self.assertRaises(HTTPException) as exc:
                    self.service.replace_rejected_attachment_for_actor(
                        issue_request_id=self.issue_request.id,
                        attachment_id=parent.id,
                        actor=self._actor(self.user),
                        payload=self._replacement_payload(
                            storage_suffix=f"closed-{request_status.value}",
                        ),
                    )

                self.assertEqual(exc.exception.status_code, 409)

    def test_ordinary_upload_paths_block_closed_request_statuses(self) -> None:
        for request_status in [
            IssueRequestStatus.REJECTED,
            IssueRequestStatus.DUPLICATE_REDIRECTED,
        ]:
            with self.subTest(request_status=request_status):
                self.issue_request.status = request_status
                self.db.add(self.issue_request)
                self.db.flush()

                with self.assertRaises(HTTPException) as upload_url_exc:
                    self.service.create_attachment_upload_url(
                        issue_request_id=self.issue_request.id,
                        actor=self._actor(self.user),
                        payload=self._upload_payload(),
                        storage_signer=_FakeStorageSigner(),
                    )
                self.assertEqual(upload_url_exc.exception.status_code, 409)

                with self.assertRaises(HTTPException) as create_exc:
                    self.service.create_attachment(
                        issue_request_id=self.issue_request.id,
                        actor=self._actor(self.user),
                        payload=self._replacement_payload(
                            storage_suffix=f"closed-create-{request_status.value}",
                        ),
                    )
                self.assertEqual(create_exc.exception.status_code, 409)

                with self.assertRaises(HTTPException) as direct_upload_exc:
                    self.service.upload_attachment(
                        issue_request_id=self.issue_request.id,
                        actor=self._actor(self.user),
                        file_name="closed.jpg",
                        content_type="image/jpeg",
                        body=b"closed",
                        storage_signer=_FakeStorageSigner(),
                )
                self.assertEqual(direct_upload_exc.exception.status_code, 409)

    def test_single_attachment_review_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment()
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                f"review_attachment used unlocked attachment fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        reviewed = self.service.review_attachment(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            reviewer=self._actor(self.admin),
            payload=IssueRequestAttachmentReview(
                status=IssueRequestAttachmentStatus.APPROVED,
                review_reason="Verified.",
            ),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(reviewed.status, IssueRequestAttachmentStatus.APPROVED)

    def test_bulk_attachment_review_locks_pending_rows_before_transition(self) -> None:
        first = self._create_attachment(storage_suffix="bulk-lock-first")
        second = self._create_attachment(storage_suffix="bulk-lock-second")
        captured_for_update_args: list[object] = []
        original_scalars = self.repository._db.scalars

        def capture_scalars(statement, *args, **kwargs):
            if "issue_request_attachments" in str(statement):
                captured_for_update_args.append(
                    getattr(statement, "_for_update_arg", None)
                )
            return original_scalars(statement, *args, **kwargs)

        self.repository._db.scalars = capture_scalars

        reviewed = self.repository.review_submitted_attachments(
            issue_request_id=self.issue_request.id,
            status=IssueRequestAttachmentStatus.APPROVED,
            reviewer_user_id=self.admin.id,
            reviewer_actor_role=self.admin.platform_role,
            reviewed_at=datetime.now(UTC),
            review_reason="Verified.",
        )

        self.assertEqual({attachment.id for attachment in reviewed}, {first.id, second.id})
        self.assertTrue(
            any(for_update_arg is not None for for_update_arg in captured_for_update_args)
        )

    def test_replacement_on_approved_request_preserves_review_requirement(self) -> None:
        self.issue_request.status = IssueRequestStatus.APPROVED
        self.db.add(self.issue_request)
        self.db.flush()
        parent = self._create_attachment(
            status=IssueRequestAttachmentStatus.REJECTED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
            storage_suffix="approved-parent",
        )

        replacement = self.service.replace_rejected_attachment_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=parent.id,
            actor=self._actor(self.user),
            payload=self._replacement_payload(storage_suffix="approved-replacement"),
        )

        self.assertEqual(replacement.status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(replacement.visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertIsNotNone(self.issue_request.pending_update_created_at)

    def test_owner_can_request_removal_of_approved_public_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="removal-request",
        )

        updated = self.service.request_attachment_removal_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
            payload=IssueRequestAttachmentRemovalRequest(
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                public_reason="I uploaded the wrong public document.",
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVAL_REQUESTED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(
            updated.removal_reason_code,
            IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
        )
        self.assertEqual(updated.public_reason, "I uploaded the wrong public document.")
        self.assertIsNone(updated.internal_reason)

        events = [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment.id
            )
            if event.event_type
            == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED
        ]
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.actor_id, self.user.id)
        self.assertEqual(event.request_id, self.issue_request.id)
        self.assertEqual(event.evidence_id, attachment.id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.REMOVAL_REQUESTED)
        self.assertEqual(event.from_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(
            event.reason_code,
            IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
        )
        self.assertEqual(event.public_reason, "I uploaded the wrong public document.")
        self.assertIsNone(event.internal_reason)

    def test_removal_request_payload_rejects_internal_reason(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentRemovalRequest(
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                public_reason="Please review removal.",
                internal_reason="Requester must not control internal notes.",
            )

    def test_only_original_uploader_can_request_removal(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="non-owner-removal",
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.request_attachment_removal_for_actor(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.other_user),
                payload=self._removal_payload(),
            )

        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(
            self._removal_request_event_count(attachment.id),
            0,
        )

    def test_removal_request_requires_approved_public_evidence(self) -> None:
        blocked_states = [
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
        ]

        for attachment_status, visibility in blocked_states:
            with self.subTest(attachment_status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"blocked-removal-{attachment_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.request_attachment_removal_for_actor(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.user),
                        payload=self._removal_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(
                    self._removal_request_event_count(attachment.id),
                    0,
                )

    def test_removal_request_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="wrong-request-removal",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()

        with self.assertRaises(HTTPException) as exc:
            self.service.request_attachment_removal_for_actor(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.user),
                payload=self._removal_payload(),
            )

        self.assertEqual(exc.exception.status_code, 404)
        self.assertEqual(self._removal_request_event_count(attachment.id), 0)

    def test_removal_request_blocks_closed_request_statuses(self) -> None:
        for request_status in [
            IssueRequestStatus.REJECTED,
            IssueRequestStatus.DUPLICATE_REDIRECTED,
        ]:
            with self.subTest(request_status=request_status):
                attachment = self._create_attachment(
                    status=IssueRequestAttachmentStatus.APPROVED,
                    visibility=IssueRequestAttachmentVisibility.PUBLIC,
                    storage_suffix=f"closed-removal-{request_status.value}",
                )
                self.issue_request.status = request_status
                self.db.add(self.issue_request)
                self.db.flush()

                with self.assertRaises(HTTPException) as exc:
                    self.service.request_attachment_removal_for_actor(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.user),
                        payload=self._removal_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(
                    self._removal_request_event_count(attachment.id),
                    0,
                )

    def test_request_removal_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="locked-removal",
        )
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                "request_attachment_removal_for_actor used unlocked attachment "
                f"fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        updated = self.service.request_attachment_removal_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
            payload=self._removal_payload(),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVAL_REQUESTED)

    def test_super_moderator_can_deny_public_removal_request(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-removal-public",
        )
        self.service.request_attachment_removal_for_actor(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.user),
            payload=self._removal_payload(public_reason="Requester explanation."),
        )
        request_event = self._latest_removal_request_event(attachment.id)
        self._assign_scope(self.super_moderator)

        updated = self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=IssueRequestAttachmentRemovalDenial(
                public_reason="The evidence remains relevant to the public record.",
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(
            updated.public_reason,
            "The evidence remains relevant to the public record.",
        )
        deny_events = self._removal_denied_events(attachment.id)
        self.assertEqual(len(deny_events), 1)
        deny_event = deny_events[0]
        self.assertEqual(
            deny_event.event_type,
            IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_DENIED,
        )
        self.assertEqual(deny_event.actor_id, self.super_moderator.id)
        self.assertEqual(deny_event.request_id, self.issue_request.id)
        self.assertEqual(deny_event.evidence_id, attachment.id)
        self.assertEqual(
            deny_event.from_status,
            IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
        )
        self.assertEqual(deny_event.to_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            deny_event.from_visibility,
            IssueRequestAttachmentVisibility.PUBLIC,
        )
        self.assertEqual(deny_event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(
            deny_event.public_reason,
            "The evidence remains relevant to the public record.",
        )
        self.assertIsNone(deny_event.internal_reason)
        self.db.refresh(request_event)
        self.assertEqual(request_event.public_reason, "Requester explanation.")

    def test_deny_removal_restores_urgently_hidden_removal_request(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
            storage_suffix="deny-removal-hidden",
        )
        self._assign_scope(self.super_moderator)

        updated = self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=IssueRequestAttachmentRemovalDenial(
                public_reason="The urgent privacy review is resolved.",
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.PUBLIC)
        deny_event = self._removal_denied_events(attachment.id)[0]
        self.assertEqual(
            deny_event.from_visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )
        self.assertEqual(deny_event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)

    def test_deny_removal_requires_super_moderator_or_admin(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-removal-role",
        )
        self._assign_scope(self.moderator)

        for actor_user in [self.user, self.moderator]:
            with self.subTest(actor=actor_user.platform_role):
                with self.assertRaises(HTTPException) as exc:
                    self.service.deny_attachment_removal_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(actor_user),
                        payload=self._denial_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 403)

        admin_result = self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._denial_payload(public_reason="Admin denial."),
        )

        self.assertEqual(admin_result.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(len(self._removal_denied_events(attachment.id)), 1)

    def test_deny_removal_requires_scope_for_super_moderator(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-removal-scope",
        )
        self._assign_scope(self.super_moderator, state="Karnataka")

        with self.assertRaises(HTTPException) as exc:
            self.service.deny_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._denial_payload(),
            )

        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(self._removal_denied_events(attachment.id), [])

    def test_deny_removal_requires_removal_requested_state(self) -> None:
        blocked_states = [
            (
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
        ]
        self._assign_scope(self.super_moderator)

        for attachment_status, visibility in blocked_states:
            with self.subTest(attachment_status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"deny-blocked-{attachment_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.deny_attachment_removal_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.super_moderator),
                        payload=self._denial_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(self._removal_denied_events(attachment.id), [])

    def test_deny_removal_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-wrong-request",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()
        self._assign_scope(self.super_moderator)

        with self.assertRaises(HTTPException) as exc:
            self.service.deny_attachment_removal_for_moderation(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._denial_payload(),
            )

        self.assertEqual(exc.exception.status_code, 404)
        self.assertEqual(self._removal_denied_events(attachment.id), [])

    def test_repeated_deny_removal_fails_without_second_event(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-repeated",
        )
        self._assign_scope(self.super_moderator)

        self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._denial_payload(public_reason="First denial."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.deny_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._denial_payload(public_reason="Second denial."),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._removal_denied_events(attachment.id)), 1)

    def test_deny_removal_payload_rejects_lifecycle_and_internal_fields(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentRemovalDenial(
                public_reason="Decision explanation.",
                status=IssueRequestAttachmentStatus.APPROVED.value,
                visibility=IssueRequestAttachmentVisibility.PUBLIC.value,
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL.value,
                internal_reason="No internal field accepted here.",
            )

    def test_deny_removal_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="locked-denial",
        )
        self._assign_scope(self.super_moderator)
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                "deny_attachment_removal_for_moderation used unlocked attachment "
                f"fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        updated = self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._denial_payload(),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.APPROVED)

    def test_super_moderator_can_approve_public_removal_request(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-removal-public",
        )
        self._assign_scope(self.super_moderator)

        updated = self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(
                public_reason="Removal is appropriate for this public record."
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(
            updated.removal_reason_code,
            IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
        )
        self.assertEqual(
            updated.public_reason,
            "Removal is appropriate for this public record.",
        )
        self.assertIsNotNone(updated.removed_at)
        self.assertEqual(updated.removed_by_user_id, self.super_moderator.id)
        self.assertNotEqual(
            updated.storage_cleanup_status,
            IssueRequestStorageCleanupStatus.COMPLETED,
        )
        approval_events = self._removal_approved_events(attachment.id)
        self.assertEqual(len(approval_events), 1)
        event = approval_events[0]
        self.assertEqual(
            event.event_type,
            IssueRequestAttachmentEventType.EVIDENCE_REMOVED,
        )
        self.assertEqual(event.actor_id, self.super_moderator.id)
        self.assertEqual(event.evidence_id, attachment.id)
        self.assertEqual(
            event.from_status,
            IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
        )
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
        self.assertEqual(
            event.public_reason,
            "Removal is appropriate for this public record.",
        )
        self.assertIsNone(event.internal_reason)
        assert event.metadata_json is not None
        self.assertEqual(
            event.metadata_json["removed_by_user_id"],
            self.super_moderator.id,
        )
        self.assertNotEqual(
            event.metadata_json["storage_cleanup_status"],
            IssueRequestStorageCleanupStatus.COMPLETED.value,
        )

    def test_approve_removal_accepts_urgently_hidden_removal_request(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
            storage_suffix="approve-removal-hidden",
        )
        self._assign_scope(self.super_moderator)

        updated = self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        approval_event = self._removal_approved_events(attachment.id)[0]
        self.assertEqual(
            approval_event.from_visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )
        self.assertEqual(
            approval_event.to_visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )

    def test_approve_removal_requires_super_moderator_or_admin(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-removal-role",
        )
        self._assign_scope(self.moderator)

        for actor_user in [self.user, self.moderator]:
            with self.subTest(actor=actor_user.platform_role):
                with self.assertRaises(HTTPException) as exc:
                    self.service.approve_attachment_removal_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(actor_user),
                        payload=self._approval_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 403)

        admin_result = self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._approval_payload(public_reason="Admin approval."),
        )

        self.assertEqual(admin_result.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(len(self._removal_approved_events(attachment.id)), 1)

    def test_approve_removal_requires_scope_for_super_moderator(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-removal-scope",
        )
        self._assign_scope(self.super_moderator, state="Karnataka")

        with self.assertRaises(HTTPException) as exc:
            self.service.approve_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._approval_payload(),
            )

        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(self._removal_approved_events(attachment.id), [])

    def test_approve_removal_requires_removal_requested_state(self) -> None:
        blocked_states = [
            (
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
        ]
        self._assign_scope(self.super_moderator)

        for attachment_status, visibility in blocked_states:
            with self.subTest(attachment_status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"approve-blocked-{attachment_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.approve_attachment_removal_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.super_moderator),
                        payload=self._approval_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(self._removal_approved_events(attachment.id), [])

    def test_approve_removal_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-wrong-request",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()
        self._assign_scope(self.super_moderator)

        with self.assertRaises(HTTPException) as exc:
            self.service.approve_attachment_removal_for_moderation(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._approval_payload(),
            )

        self.assertEqual(exc.exception.status_code, 404)
        self.assertEqual(self._removal_approved_events(attachment.id), [])

    def test_repeated_approve_removal_fails_without_second_event(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-repeated",
        )
        self._assign_scope(self.super_moderator)

        self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(public_reason="First approval."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.approve_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._approval_payload(public_reason="Second approval."),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._removal_approved_events(attachment.id)), 1)

    def test_approve_then_deny_removal_stale_decision_fails_without_extra_event(
        self,
    ) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-then-deny",
        )
        self._assign_scope(self.super_moderator)

        self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(public_reason="Removal approved."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.deny_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._denial_payload(public_reason="Too late to deny."),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._removal_approved_events(attachment.id)), 1)
        self.assertEqual(self._removal_denied_events(attachment.id), [])

    def test_deny_then_approve_removal_stale_decision_fails_without_extra_event(
        self,
    ) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="deny-then-approve",
        )
        self._assign_scope(self.super_moderator)

        self.service.deny_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._denial_payload(public_reason="Removal denied."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.approve_attachment_removal_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._approval_payload(public_reason="Too late to approve."),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._removal_denied_events(attachment.id)), 1)
        self.assertEqual(self._removal_approved_events(attachment.id), [])

    def test_approve_removal_payload_rejects_lifecycle_and_internal_fields(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentRemovalApproval(
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                public_reason="Decision explanation.",
                status=IssueRequestAttachmentStatus.REMOVED.value,
                visibility=IssueRequestAttachmentVisibility.HIDDEN.value,
                internal_reason="No internal field accepted here.",
            )

    def test_approve_removal_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="locked-approval",
        )
        self._assign_scope(self.super_moderator)
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                "approve_attachment_removal_for_moderation used unlocked attachment "
                f"fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        updated = self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)

    def test_super_moderator_can_restore_public_visibility_suppression(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="restore-approved-hide",
        )
        self._assign_scope(self.super_moderator)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._hide_payload(
                internal_reason="Approved evidence needs context review.",
            ),
        )

        updated = self.service.restore_hidden_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._restore_payload(
                internal_reason="Context review cleared the image.",
                public_reason="Evidence restored after review.",
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(updated.internal_reason, "Context review cleared the image.")
        self.assertEqual(updated.public_reason, "Evidence restored after review.")
        restore_events = self._restored_events(attachment.id)
        self.assertEqual(len(restore_events), 1)
        event = restore_events[0]
        self.assertEqual(
            event.event_type,
            IssueRequestAttachmentEventType.EVIDENCE_RESTORED,
        )
        self.assertEqual(event.actor_id, self.super_moderator.id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.HIDDEN)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(
            event.from_visibility,
            IssueRequestAttachmentVisibility.HIDDEN,
        )
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.internal_reason, "Context review cleared the image.")
        self.assertEqual(event.public_reason, "Evidence restored after review.")

    def test_restore_requires_super_moderator_or_admin(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="restore-role",
        )
        self._assign_scope(self.super_moderator)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._hide_payload(),
        )
        self._assign_scope(self.moderator)

        for actor_user in [self.user, self.moderator]:
            with self.subTest(actor=actor_user.platform_role):
                with self.assertRaises(HTTPException) as exc:
                    self.service.restore_hidden_attachment_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(actor_user),
                        payload=self._restore_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 403)

        admin_result = self.service.restore_hidden_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._restore_payload(internal_reason="Admin restore."),
        )

        self.assertEqual(admin_result.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(len(self._restored_events(attachment.id)), 1)

    def test_restore_requires_scope_for_super_moderator(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="restore-scope",
        )
        self._assign_scope(self.admin)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._hide_payload(),
        )
        self._assign_scope(self.super_moderator, state="Karnataka")

        with self.assertRaises(HTTPException) as exc:
            self.service.restore_hidden_attachment_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._restore_payload(),
            )

        self.assertEqual(exc.exception.status_code, 403)
        self.assertEqual(self._restored_events(attachment.id), [])

    def test_restore_denies_non_public_suppression_hidden_evidence(self) -> None:
        self._assign_scope(self.super_moderator)
        blocked_cases = [
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
                self._hide_payload(
                    internal_reason="Pending evidence needs quarantine.",
                    public_reason="Hidden while evidence is reviewed.",
                ),
                "restore-pending-quarantine",
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                self._hide_payload(
                    reason_code=IssueRequestEvidenceReasonCode.SAFETY_RISK,
                    internal_reason="Removal-requested evidence exposes a witness.",
                    public_reason="Hidden while removal is reviewed.",
                ),
                "restore-urgent-removal",
            ),
        ]

        for attachment_status, visibility, hide_payload, suffix in blocked_cases:
            with self.subTest(status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=suffix,
                )
                self.service.hide_attachment_for_moderation(
                    issue_request_id=self.issue_request.id,
                    attachment_id=attachment.id,
                    actor=self._actor(self.super_moderator),
                    payload=hide_payload,
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.restore_hidden_attachment_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.super_moderator),
                        payload=self._restore_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(self._restored_events(attachment.id), [])

    def test_restore_denies_terminal_and_ambiguous_hidden_evidence(self) -> None:
        blocked_cases = [
            (
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
                "restore-no-event",
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
                "restore-cancelled",
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
                "restore-removed",
            ),
        ]
        self._assign_scope(self.super_moderator)

        for attachment_status, visibility, suffix in blocked_cases:
            with self.subTest(status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=suffix,
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.restore_hidden_attachment_for_moderation(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.super_moderator),
                        payload=self._restore_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(self._restored_events(attachment.id), [])

    def test_restore_requires_latest_hide_event_to_match_current_hidden_state(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="restore-ambiguous-history",
        )
        self._assign_scope(self.super_moderator)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._hide_payload(),
        )
        self.repository.record_attachment_event(
            EvidenceLifecycleEventDraft(
                event_type=IssueRequestAttachmentEventType.EVIDENCE_TYPE_UPDATED,
                request_id=attachment.issue_request_id,
                room_id=None,
                evidence_id=attachment.id,
                actor_id=self.super_moderator.id,
                actor_role=PlatformRole.SUPER_MODERATOR.value,
                from_status=IssueRequestAttachmentStatus.HIDDEN,
                to_status=IssueRequestAttachmentStatus.HIDDEN,
                from_visibility=IssueRequestAttachmentVisibility.HIDDEN,
                to_visibility=IssueRequestAttachmentVisibility.HIDDEN,
                reason_code=None,
                internal_reason=None,
                public_reason=None,
                metadata={"note": "Later event makes restore lineage ambiguous."},
                created_at=datetime.now(UTC),
            )
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.restore_hidden_attachment_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._restore_payload(),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(self._restored_events(attachment.id), [])

    def test_repeated_restore_fails_without_second_event(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="restore-repeated",
        )
        self._assign_scope(self.super_moderator)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._hide_payload(),
        )
        self.service.restore_hidden_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._restore_payload(internal_reason="First restore."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.restore_hidden_attachment_for_moderation(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._restore_payload(internal_reason="Second restore."),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._restored_events(attachment.id)), 1)

    def test_restore_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.HIDDEN,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
            storage_suffix="restore-wrong-request",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()
        self._assign_scope(self.super_moderator)

        with self.assertRaises(HTTPException) as exc:
            self.service.restore_hidden_attachment_for_moderation(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.super_moderator),
                payload=self._restore_payload(),
            )

        self.assertEqual(exc.exception.status_code, 404)
        self.assertEqual(self._restored_events(attachment.id), [])

    def test_restore_payload_rejects_lifecycle_and_reason_code_fields(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentRestore(
                internal_reason="Risk cleared.",
                public_reason="Evidence restored.",
                reason_code=IssueRequestEvidenceReasonCode.PRIVACY_RISK.value,
                status=IssueRequestAttachmentStatus.APPROVED.value,
                visibility=IssueRequestAttachmentVisibility.PUBLIC.value,
            )

    def test_restore_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="locked-restore",
        )
        self._assign_scope(self.super_moderator)
        self.service.hide_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._hide_payload(),
        )
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                "restore_hidden_attachment_for_moderation used unlocked attachment "
                f"fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        updated = self.service.restore_hidden_attachment_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._restore_payload(),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.APPROVED)

    def test_admin_can_force_remove_approved_public_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="force-approved-public",
        )

        updated = self.service.force_remove_attachment_for_admin(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._force_remove_payload(
                public_reason="Evidence removed for policy reasons."
            ),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(
            updated.removal_reason_code,
            IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT,
        )
        self.assertEqual(updated.internal_reason, "Emergency removal is required.")
        self.assertEqual(updated.public_reason, "Evidence removed for policy reasons.")
        self.assertIsNotNone(updated.removed_at)
        self.assertEqual(updated.removed_by_user_id, self.admin.id)
        self.assertNotEqual(
            updated.storage_cleanup_status,
            IssueRequestStorageCleanupStatus.COMPLETED,
        )
        events = self._force_removed_events(attachment.id)
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(
            event.event_type,
            IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED,
        )
        self.assertEqual(event.actor_id, self.admin.id)
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(event.from_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(event.reason_code, IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT)
        self.assertEqual(event.internal_reason, "Emergency removal is required.")
        self.assertEqual(event.public_reason, "Evidence removed for policy reasons.")
        assert event.metadata_json is not None
        self.assertEqual(event.metadata_json["removed_by_user_id"], self.admin.id)
        self.assertNotEqual(
            event.metadata_json["storage_cleanup_status"],
            IssueRequestStorageCleanupStatus.COMPLETED.value,
        )

    def test_admin_can_force_remove_removal_requested_and_hidden_evidence(self) -> None:
        allowed_cases = [
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                "force-removal-requested-public",
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.HIDDEN,
                "force-removal-requested-hidden",
            ),
            (
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
                "force-hidden",
            ),
        ]

        for attachment_status, visibility, suffix in allowed_cases:
            with self.subTest(status=attachment_status, visibility=visibility):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=suffix,
                )

                updated = self.service.force_remove_attachment_for_admin(
                    issue_request_id=self.issue_request.id,
                    attachment_id=attachment.id,
                    actor=self._actor(self.admin),
                    payload=self._force_remove_payload(),
                )

                self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)
                self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.HIDDEN)
                self.assertEqual(len(self._force_removed_events(attachment.id)), 1)

    def test_super_admin_can_force_remove_evidence(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="force-super-admin",
        )

        updated = self.service.force_remove_attachment_for_admin(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_admin),
            payload=self._force_remove_payload(),
        )

        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(updated.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(updated.removed_by_user_id, self.super_admin.id)
        self.assertEqual(len(self._force_removed_events(attachment.id)), 1)

    def test_force_remove_is_admin_only(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="force-role",
        )
        self._assign_scope(self.super_moderator)
        self._assign_scope(self.moderator)

        for actor_user in [self.user, self.moderator, self.super_moderator]:
            with self.subTest(actor=actor_user.platform_role):
                with self.assertRaises(HTTPException) as exc:
                    self.service.force_remove_attachment_for_admin(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(actor_user),
                        payload=self._force_remove_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 403)

        self.assertEqual(self._force_removed_events(attachment.id), [])

    def test_force_remove_rejects_unsupported_states(self) -> None:
        blocked_cases = [
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
        ]

        for attachment_status, visibility in blocked_cases:
            with self.subTest(status=attachment_status):
                attachment = self._create_attachment(
                    status=attachment_status,
                    visibility=visibility,
                    storage_suffix=f"force-blocked-{attachment_status.value}",
                )

                with self.assertRaises(HTTPException) as exc:
                    self.service.force_remove_attachment_for_admin(
                        issue_request_id=self.issue_request.id,
                        attachment_id=attachment.id,
                        actor=self._actor(self.admin),
                        payload=self._force_remove_payload(),
                    )

                self.assertEqual(exc.exception.status_code, 409)
                self.assertEqual(self._force_removed_events(attachment.id), [])

    def test_force_remove_attachment_id_outside_issue_request_is_not_found(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="force-wrong-request",
        )
        other_issue_request = IssueRequest(
            creator_user_id=self.user.id,
            title="Other request",
            description="Different request.",
            topic="roads",
            scope="Locality",
            location="Dispur, Assam",
            evidence_note="",
        )
        self.db.add(other_issue_request)
        self.db.flush()

        with self.assertRaises(HTTPException) as exc:
            self.service.force_remove_attachment_for_admin(
                issue_request_id=other_issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.admin),
                payload=self._force_remove_payload(),
            )

        self.assertEqual(exc.exception.status_code, 404)
        self.assertEqual(self._force_removed_events(attachment.id), [])

    def test_repeated_force_remove_fails_without_second_event(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="force-repeated",
        )

        self.service.force_remove_attachment_for_admin(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._force_remove_payload(),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.force_remove_attachment_for_admin(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.admin),
                payload=self._force_remove_payload(
                    internal_reason="Second removal attempt."
                ),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._force_removed_events(attachment.id)), 1)

    def test_force_remove_after_removal_approval_fails_without_second_event(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="approve-then-force",
        )
        self._assign_scope(self.super_moderator)

        self.service.approve_attachment_removal_for_moderation(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.super_moderator),
            payload=self._approval_payload(public_reason="Removal approved."),
        )

        with self.assertRaises(HTTPException) as exc:
            self.service.force_remove_attachment_for_admin(
                issue_request_id=self.issue_request.id,
                attachment_id=attachment.id,
                actor=self._actor(self.admin),
                payload=self._force_remove_payload(
                    internal_reason="Too late to force remove."
                ),
            )

        self.assertEqual(exc.exception.status_code, 409)
        self.assertEqual(len(self._removal_approved_events(attachment.id)), 1)
        self.assertEqual(self._force_removed_events(attachment.id), [])

    def test_force_remove_payload_rejects_lifecycle_and_cleanup_fields(self) -> None:
        with self.assertRaises(ValidationError):
            IssueRequestAttachmentForceRemove(
                reason_code=IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT,
                internal_reason="Emergency removal is required.",
                public_reason="Evidence removed for policy reasons.",
                status=IssueRequestAttachmentStatus.REMOVED.value,
                visibility=IssueRequestAttachmentVisibility.HIDDEN.value,
                storage_cleanup_status=IssueRequestStorageCleanupStatus.COMPLETED.value,
            )

    def test_force_remove_fetches_attachment_for_update(self) -> None:
        attachment = self._create_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_suffix="locked-force-remove",
        )
        locked_calls: list[str] = []
        original_locked_fetch = self.service._repository.get_attachment_by_id_for_update

        def locked_fetch(attachment_id: str):
            locked_calls.append(attachment_id)
            return original_locked_fetch(attachment_id)

        def unlocked_fetch(attachment_id: str):
            raise AssertionError(
                "force_remove_attachment_for_admin used unlocked attachment "
                f"fetch for {attachment_id}"
            )

        self.service._repository.get_attachment_by_id_for_update = locked_fetch
        self.service._repository.get_attachment_by_id = unlocked_fetch

        updated = self.service.force_remove_attachment_for_admin(
            issue_request_id=self.issue_request.id,
            attachment_id=attachment.id,
            actor=self._actor(self.admin),
            payload=self._force_remove_payload(),
        )

        self.assertEqual(locked_calls, [attachment.id])
        self.assertEqual(updated.status, IssueRequestAttachmentStatus.REMOVED)

    def _create_attachment(
        self,
        *,
        evidence_type: IssueRequestEvidenceType = IssueRequestEvidenceType.OTHER,
        status: IssueRequestAttachmentStatus = IssueRequestAttachmentStatus.PENDING_REVIEW,
        visibility: IssueRequestAttachmentVisibility = IssueRequestAttachmentVisibility.PRIVATE,
        storage_suffix: str | None = None,
    ) -> IssueRequestAttachment:
        storage_suffix = storage_suffix or status.value
        attachment = self.repository.create_attachment(
            issue_request_id=self.issue_request.id,
            uploader_user_id=self.user.id,
            actor_role=PlatformRole.NORMAL_USER.value,
            attachment_type=IssueRequestAttachmentType.IMAGE,
            evidence_type=evidence_type,
            file_name="road.jpg",
            content_type="image/jpeg",
            size_bytes=100,
            storage_key=f"issue-requests/{self.issue_request.id}/road-{storage_suffix}.jpg",
        )
        if status != IssueRequestAttachmentStatus.PENDING_REVIEW:
            attachment.status = status
            attachment.visibility = visibility
            self.db.add(attachment)
            self.db.flush()
            self.db.refresh(attachment)
        return attachment

    def _replacement_payload(
        self,
        *,
        storage_suffix: str | None = None,
        storage_key: str | None = None,
    ) -> IssueRequestAttachmentReplacementCreate:
        storage_suffix = storage_suffix or "replacement"
        return IssueRequestAttachmentReplacementCreate(
            evidence_type=IssueRequestEvidenceType.OFFICIAL_DOCUMENT,
            file_name="replacement.pdf",
            content_type="application/pdf",
            size_bytes=200,
            storage_key=(
                storage_key
                or f"issue-requests/{self.issue_request.id}/{storage_suffix}.pdf"
            ),
        )

    @staticmethod
    def _removal_payload(
        *,
        public_reason: str = "Please review this evidence removal request.",
    ) -> IssueRequestAttachmentRemovalRequest:
        return IssueRequestAttachmentRemovalRequest(
            reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
            public_reason=public_reason,
        )

    def _removal_request_event_count(self, attachment_id: str) -> int:
        return len(
            [
                event
                for event in self.repository.list_attachment_events(
                    attachment_id=attachment_id
                )
                if event.event_type
                == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED
            ]
        )

    def _latest_removal_request_event(self, attachment_id: str):
        events = [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment_id
            )
            if event.event_type
            == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED
        ]
        return events[-1]

    def _removal_denied_events(self, attachment_id: str):
        return [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment_id
            )
            if event.event_type
            == IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_DENIED
        ]

    def _denial_payload(
        self,
        *,
        public_reason: str = "This evidence should remain in the public record.",
    ) -> IssueRequestAttachmentRemovalDenial:
        return IssueRequestAttachmentRemovalDenial(public_reason=public_reason)

    @staticmethod
    def _approval_payload(
        *,
        public_reason: str = "This evidence should be removed from the public record.",
    ) -> IssueRequestAttachmentRemovalApproval:
        return IssueRequestAttachmentRemovalApproval(
            reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
            public_reason=public_reason,
        )

    @staticmethod
    def _hide_payload(
        *,
        reason_code: IssueRequestEvidenceReasonCode = (
            IssueRequestEvidenceReasonCode.MISLEADING_CONTEXT
        ),
        internal_reason: str = "Approved evidence needs temporary review.",
        public_reason: str | None = None,
    ) -> IssueRequestAttachmentHide:
        return IssueRequestAttachmentHide(
            reason_code=reason_code,
            internal_reason=internal_reason,
            public_reason=public_reason,
        )

    @staticmethod
    def _restore_payload(
        *,
        internal_reason: str = "Restoration review is complete.",
        public_reason: str | None = None,
    ) -> IssueRequestAttachmentRestore:
        return IssueRequestAttachmentRestore(
            internal_reason=internal_reason,
            public_reason=public_reason,
        )

    @staticmethod
    def _force_remove_payload(
        *,
        reason_code: IssueRequestEvidenceReasonCode = (
            IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT
        ),
        internal_reason: str = "Emergency removal is required.",
        public_reason: str | None = None,
    ) -> IssueRequestAttachmentForceRemove:
        return IssueRequestAttachmentForceRemove(
            reason_code=reason_code,
            internal_reason=internal_reason,
            public_reason=public_reason,
        )

    def _removal_approved_events(self, attachment_id: str):
        return [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment_id
            )
            if event.event_type == IssueRequestAttachmentEventType.EVIDENCE_REMOVED
        ]

    def _restored_events(self, attachment_id: str):
        return [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment_id
            )
            if event.event_type == IssueRequestAttachmentEventType.EVIDENCE_RESTORED
        ]

    def _force_removed_events(self, attachment_id: str):
        return [
            event
            for event in self.repository.list_attachment_events(
                attachment_id=attachment_id
            )
            if event.event_type
            == IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED
        ]

    def _assign_scope(
        self,
        user: User,
        *,
        state: str = "Assam",
    ) -> None:
        self.db.add(
            ModeratorAssignment(
                user_id=user.id,
                assigned_by_admin_id=self.admin.id,
                state=state,
                allowed_actions=[ModeratorAction.REVIEW_ISSUE_REQUESTS.value],
            )
        )
        self.db.flush()

    @staticmethod
    def _upload_payload() -> IssueRequestAttachmentUploadCreate:
        return IssueRequestAttachmentUploadCreate(
            file_name="upload.jpg",
            content_type="image/jpeg",
            size_bytes=100,
        )

    @staticmethod
    def _actor(user: User) -> ActorContext:
        return ActorContext(
            user_id=user.id,
            clerk_user_id=user.clerk_user_id,
            platform_role=PlatformRole(user.platform_role),
        )


class _FakeStorageSigner:
    def create_upload_url(
        self,
        *,
        storage_key: str,
        content_type: str,
        expires_in_seconds: int = 900,
    ):
        raise AssertionError("upload signing should not be reached")

    def create_download_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int = 900,
    ) -> str:
        return f"https://storage.test/{storage_key}?expires={expires_in_seconds}"
