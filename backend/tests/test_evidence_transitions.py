import unittest
from datetime import UTC, datetime

from crox.issue_requests.evidence_transitions import (
    EvidenceLifecycleEventDraft,
    EvidenceTransitionCommand,
    EvidenceTransitionContext,
    EvidenceTransitionError,
    apply_evidence_transition,
    evidence_reason_requirements_for_command,
)
from crox.issue_requests.models import (
    IssueRequestAttachment,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceReasonCode,
    IssueRequestStorageCleanupStatus,
)


class EvidenceTransitionTest(unittest.TestCase):
    def test_reason_requirements_are_command_specific_and_explicit(self) -> None:
        cases = [
            (
                EvidenceTransitionCommand.APPROVE,
                {
                    "reason_code": False,
                    "review_reason": False,
                    "public_reason": False,
                    "internal_reason": False,
                },
            ),
            (
                EvidenceTransitionCommand.REJECT,
                {
                    "reason_code": False,
                    "review_reason": True,
                    "public_reason": False,
                    "internal_reason": False,
                },
            ),
            (
                EvidenceTransitionCommand.HIDE,
                {
                    "reason_code": True,
                    "review_reason": False,
                    "public_reason": False,
                    "internal_reason": True,
                },
            ),
            (
                EvidenceTransitionCommand.REQUEST_REMOVAL,
                {
                    "reason_code": True,
                    "review_reason": False,
                    "public_reason": True,
                    "internal_reason": False,
                },
            ),
            (
                EvidenceTransitionCommand.DENY_REMOVAL,
                {
                    "reason_code": False,
                    "review_reason": False,
                    "public_reason": True,
                    "internal_reason": False,
                },
            ),
            (
                EvidenceTransitionCommand.APPROVE_REMOVAL,
                {
                    "reason_code": True,
                    "review_reason": False,
                    "public_reason": False,
                    "internal_reason": False,
                },
            ),
            (
                EvidenceTransitionCommand.RESTORE,
                {
                    "reason_code": False,
                    "review_reason": False,
                    "public_reason": False,
                    "internal_reason": True,
                },
            ),
            (
                EvidenceTransitionCommand.FORCE_REMOVE,
                {
                    "reason_code": True,
                    "review_reason": False,
                    "public_reason": False,
                    "internal_reason": True,
                },
            ),
        ]

        for command, expected in cases:
            with self.subTest(command=command):
                requirements = evidence_reason_requirements_for_command(command)
                self.assertEqual(requirements.requires_reason_code, expected["reason_code"])
                self.assertEqual(
                    requirements.requires_review_reason,
                    expected["review_reason"],
                )
                self.assertEqual(
                    requirements.requires_public_reason,
                    expected["public_reason"],
                )
                self.assertEqual(
                    requirements.requires_internal_reason,
                    expected["internal_reason"],
                )

    def test_valid_transitions_derive_visibility(self) -> None:
        cases = [
            (
                EvidenceTransitionCommand.APPROVE,
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                EvidenceTransitionCommand.REJECT,
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
                IssueRequestAttachmentStatus.REJECTED,
                IssueRequestAttachmentVisibility.PRIVATE,
            ),
            (
                EvidenceTransitionCommand.HIDE,
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                IssueRequestAttachmentVisibility.PRIVATE,
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.HIDE,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.HIDE,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.REQUEST_REMOVAL,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                EvidenceTransitionCommand.DENY_REMOVAL,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                EvidenceTransitionCommand.APPROVE_REMOVAL,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.RESTORE,
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
            ),
            (
                EvidenceTransitionCommand.FORCE_REMOVE,
                IssueRequestAttachmentStatus.APPROVED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.FORCE_REMOVE,
                IssueRequestAttachmentStatus.HIDDEN,
                IssueRequestAttachmentVisibility.HIDDEN,
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
            (
                EvidenceTransitionCommand.FORCE_REMOVE,
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                IssueRequestAttachmentVisibility.PUBLIC,
                IssueRequestAttachmentStatus.REMOVED,
                IssueRequestAttachmentVisibility.HIDDEN,
            ),
        ]

        for command, current_status, current_visibility, next_status, next_visibility in cases:
            with self.subTest(command=command, current_status=current_status):
                attachment = _attachment(
                    status=current_status,
                    visibility=current_visibility,
                )

                apply_evidence_transition(
                    attachment=attachment,
                    command=command,
                    context=_context_for(command),
                    record_event=_ignore_event,
                )

                self.assertEqual(attachment.status, next_status)
                self.assertEqual(attachment.visibility, next_visibility)

    def test_successful_transition_creates_one_event_payload(self) -> None:
        now = datetime(2026, 9, 18, 11, 0, tzinfo=UTC)
        attachment = _attachment()
        events: list[EvidenceLifecycleEventDraft] = []

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.APPROVE,
            context=EvidenceTransitionContext(
                actor_id="actor_1",
                actor_role="moderator",
                now=now,
            ),
            record_event=events.append,
        )

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event_type, "evidence_approved")
        self.assertEqual(event.request_id, "request_1")
        self.assertEqual(event.evidence_id, attachment.id)
        self.assertEqual(event.actor_id, "actor_1")
        self.assertEqual(event.actor_role, "moderator")
        self.assertEqual(event.from_status, IssueRequestAttachmentStatus.PENDING_REVIEW)
        self.assertEqual(event.to_status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(event.from_visibility, IssueRequestAttachmentVisibility.PRIVATE)
        self.assertEqual(event.to_visibility, IssueRequestAttachmentVisibility.PUBLIC)
        self.assertEqual(event.created_at, now)

    def test_failed_transition_creates_no_event_payload(self) -> None:
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )
        events: list[EvidenceLifecycleEventDraft] = []

        with self.assertRaises(EvidenceTransitionError):
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.REJECT,
                context=_context_for(EvidenceTransitionCommand.REJECT),
                record_event=events.append,
            )

        self.assertEqual(events, [])

    def test_transition_event_records_reason_fields(self) -> None:
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )
        events: list[EvidenceLifecycleEventDraft] = []

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.HIDE,
            context=EvidenceTransitionContext(
                actor_id="actor_1",
                actor_role="admin",
                reason_code=IssueRequestEvidenceReasonCode.PRIVACY_RISK,
                internal_reason="Contains a private phone number.",
                public_reason="Hidden for privacy review.",
            ),
            record_event=events.append,
        )

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event_type, "evidence_hidden")
        self.assertEqual(event.reason_code, IssueRequestEvidenceReasonCode.PRIVACY_RISK)
        self.assertEqual(event.internal_reason, "Contains a private phone number.")
        self.assertEqual(event.public_reason, "Hidden for privacy review.")

    def test_removal_event_records_removal_metadata(self) -> None:
        now = datetime(2026, 9, 18, 12, 15, tzinfo=UTC)
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        )
        events: list[EvidenceLifecycleEventDraft] = []

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.APPROVE_REMOVAL,
            context=EvidenceTransitionContext(
                actor_id="actor_1",
                actor_role="super_moderator",
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                now=now,
            ),
            record_event=events.append,
        )

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.event_type, "evidence_removed")
        self.assertEqual(event.metadata["removed_at"], now.isoformat())
        self.assertEqual(event.metadata["removed_by_user_id"], "actor_1")
        self.assertEqual(event.metadata["storage_cleanup_status"], "pending")

    def test_invalid_transitions_are_rejected(self) -> None:
        invalid_cases = [
            (IssueRequestAttachmentStatus.APPROVED, EvidenceTransitionCommand.APPROVE),
            (IssueRequestAttachmentStatus.APPROVED, EvidenceTransitionCommand.REJECT),
            (IssueRequestAttachmentStatus.REJECTED, EvidenceTransitionCommand.APPROVE),
            (
                IssueRequestAttachmentStatus.REJECTED,
                EvidenceTransitionCommand.FORCE_REMOVE,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                EvidenceTransitionCommand.APPROVE,
            ),
            (
                IssueRequestAttachmentStatus.REMOVED,
                EvidenceTransitionCommand.REQUEST_REMOVAL,
            ),
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                EvidenceTransitionCommand.FORCE_REMOVE,
            ),
            (
                IssueRequestAttachmentStatus.PENDING_REVIEW,
                EvidenceTransitionCommand.REQUEST_REMOVAL,
            ),
            (
                IssueRequestAttachmentStatus.HIDDEN,
                EvidenceTransitionCommand.REJECT,
            ),
            (
                IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                EvidenceTransitionCommand.REJECT,
            ),
            (IssueRequestAttachmentStatus.CANCELLED, EvidenceTransitionCommand.APPROVE),
            (IssueRequestAttachmentStatus.CANCELLED, EvidenceTransitionCommand.REJECT),
            (IssueRequestAttachmentStatus.CANCELLED, EvidenceTransitionCommand.HIDE),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                EvidenceTransitionCommand.REQUEST_REMOVAL,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                EvidenceTransitionCommand.DENY_REMOVAL,
            ),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                EvidenceTransitionCommand.APPROVE_REMOVAL,
            ),
            (IssueRequestAttachmentStatus.CANCELLED, EvidenceTransitionCommand.RESTORE),
            (
                IssueRequestAttachmentStatus.CANCELLED,
                EvidenceTransitionCommand.FORCE_REMOVE,
            ),
        ]

        for current_status, command in invalid_cases:
            with self.subTest(current_status=current_status, command=command):
                attachment = _attachment(
                    status=current_status,
                    visibility=_valid_visibility_for_status(current_status),
                )

                with self.assertRaises(EvidenceTransitionError) as error:
                    apply_evidence_transition(
                        attachment=attachment,
                        command=command,
                        context=_context_for(command),
                        record_event=_ignore_event,
                    )

                self.assertIn(current_status.value, str(error.exception))
                self.assertIn(command.value, str(error.exception))

    def test_actor_id_is_required_for_every_transition(self) -> None:
        attachment = _attachment()

        with self.assertRaises(EvidenceTransitionError) as error:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.APPROVE,
                context=EvidenceTransitionContext(actor_id=None),
                record_event=_ignore_event,
            )

        self.assertIn("actor_id is required", str(error.exception))

    def test_required_metadata_is_validated(self) -> None:
        cases = [
            (
                EvidenceTransitionCommand.REJECT,
                _attachment(),
                EvidenceTransitionContext(actor_id="actor_1"),
                "review_reason is required",
            ),
            (
                EvidenceTransitionCommand.HIDE,
                _attachment(),
                EvidenceTransitionContext(
                    actor_id="actor_1",
                    reason_code=IssueRequestEvidenceReasonCode.PRIVACY_RISK,
                ),
                "internal_reason is required",
            ),
            (
                EvidenceTransitionCommand.REQUEST_REMOVAL,
                _attachment(
                    status=IssueRequestAttachmentStatus.APPROVED,
                    visibility=IssueRequestAttachmentVisibility.PUBLIC,
                ),
                EvidenceTransitionContext(
                    actor_id="actor_1",
                    reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                ),
                "public_reason is required",
            ),
            (
                EvidenceTransitionCommand.DENY_REMOVAL,
                _attachment(
                    status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
                    visibility=IssueRequestAttachmentVisibility.PUBLIC,
                ),
                EvidenceTransitionContext(actor_id="actor_1"),
                "public_reason is required",
            ),
            (
                EvidenceTransitionCommand.FORCE_REMOVE,
                _attachment(
                    status=IssueRequestAttachmentStatus.APPROVED,
                    visibility=IssueRequestAttachmentVisibility.PUBLIC,
                ),
                EvidenceTransitionContext(
                    actor_id="actor_1",
                    reason_code=IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT,
                ),
                "internal_reason is required",
            ),
        ]

        for command, attachment, context, message in cases:
            with self.subTest(command=command):
                with self.assertRaises(EvidenceTransitionError) as error:
                    apply_evidence_transition(
                        attachment=attachment,
                        command=command,
                        context=context,
                        record_event=_ignore_event,
                    )
                self.assertIn(message, str(error.exception))

    def test_removal_commands_generate_removal_metadata_without_completing_cleanup(
        self,
    ) -> None:
        now = datetime(2026, 9, 18, 10, 30, tzinfo=UTC)
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
            storage_cleanup_status=IssueRequestStorageCleanupStatus.COMPLETED,
        )

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.APPROVE_REMOVAL,
            context=EvidenceTransitionContext(
                actor_id="actor_1",
                reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
                now=now,
            ),
            record_event=_ignore_event,
        )

        self.assertEqual(attachment.status, IssueRequestAttachmentStatus.REMOVED)
        self.assertEqual(attachment.visibility, IssueRequestAttachmentVisibility.HIDDEN)
        self.assertEqual(attachment.removed_at, now)
        self.assertEqual(attachment.removed_by_user_id, "actor_1")
        self.assertEqual(
            attachment.storage_cleanup_status,
            IssueRequestStorageCleanupStatus.PENDING,
        )

    def test_restore_only_returns_hidden_evidence_to_approved_public(self) -> None:
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.HIDDEN,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
        )

        apply_evidence_transition(
            attachment=attachment,
            command=EvidenceTransitionCommand.RESTORE,
            context=EvidenceTransitionContext(
                actor_id="actor_1",
                internal_reason="Risk cleared.",
            ),
            record_event=_ignore_event,
        )

        self.assertEqual(attachment.status, IssueRequestAttachmentStatus.APPROVED)
        self.assertEqual(attachment.visibility, IssueRequestAttachmentVisibility.PUBLIC)

    def test_invalid_current_status_visibility_is_rejected_before_mutation(self) -> None:
        attachment = _attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
        )

        with self.assertRaises(EvidenceTransitionError) as error:
            apply_evidence_transition(
                attachment=attachment,
                command=EvidenceTransitionCommand.HIDE,
                context=_context_for(EvidenceTransitionCommand.HIDE),
                record_event=_ignore_event,
            )

        self.assertIn("current status and visibility are inconsistent", str(error.exception))


def _attachment(
    *,
    status: IssueRequestAttachmentStatus = IssueRequestAttachmentStatus.PENDING_REVIEW,
    visibility: IssueRequestAttachmentVisibility = IssueRequestAttachmentVisibility.PRIVATE,
    storage_cleanup_status: IssueRequestStorageCleanupStatus = (
        IssueRequestStorageCleanupStatus.PENDING
    ),
) -> IssueRequestAttachment:
    return IssueRequestAttachment(
        issue_request_id="request_1",
        uploader_user_id="user_1",
        attachment_type=IssueRequestAttachmentType.IMAGE,
        file_name="evidence.jpg",
        content_type="image/jpeg",
        size_bytes=100,
        storage_key=f"issue-requests/request_1/{status.value}.jpg",
        status=status,
        visibility=visibility,
        storage_cleanup_status=storage_cleanup_status,
    )


def _context_for(command: EvidenceTransitionCommand) -> EvidenceTransitionContext:
    if command == EvidenceTransitionCommand.REJECT:
        return EvidenceTransitionContext(actor_id="actor_1", review_reason="Not usable.")
    if command == EvidenceTransitionCommand.HIDE:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            reason_code=IssueRequestEvidenceReasonCode.PRIVACY_RISK,
            internal_reason="Contains sensitive details.",
        )
    if command == EvidenceTransitionCommand.REQUEST_REMOVAL:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
            public_reason="Uploader requested removal.",
        )
    if command == EvidenceTransitionCommand.DENY_REMOVAL:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            public_reason="Evidence remains part of the public record.",
        )
    if command == EvidenceTransitionCommand.APPROVE_REMOVAL:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            reason_code=IssueRequestEvidenceReasonCode.USER_REQUESTED_REMOVAL,
        )
    if command == EvidenceTransitionCommand.RESTORE:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            internal_reason="Restored after review.",
        )
    if command == EvidenceTransitionCommand.FORCE_REMOVE:
        return EvidenceTransitionContext(
            actor_id="actor_1",
            reason_code=IssueRequestEvidenceReasonCode.ILLEGAL_CONTENT,
            internal_reason="Emergency removal required.",
        )
    return EvidenceTransitionContext(actor_id="actor_1")


def _ignore_event(_: EvidenceLifecycleEventDraft) -> None:
    return None


def _valid_visibility_for_status(
    status: IssueRequestAttachmentStatus,
) -> IssueRequestAttachmentVisibility:
    if status == IssueRequestAttachmentStatus.APPROVED:
        return IssueRequestAttachmentVisibility.PUBLIC
    if status in {
        IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.REMOVED,
        IssueRequestAttachmentStatus.CANCELLED,
    }:
        return IssueRequestAttachmentVisibility.HIDDEN
    if status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED:
        return IssueRequestAttachmentVisibility.PUBLIC
    return IssueRequestAttachmentVisibility.PRIVATE


if __name__ == "__main__":
    unittest.main()
