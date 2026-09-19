from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Callable

from crox.issue_requests.models import (
    IssueRequestAttachment,
    IssueRequestAttachmentEventType,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentVisibility,
    IssueRequestEvidenceReasonCode,
    IssueRequestStorageCleanupStatus,
    is_valid_attachment_state,
    visibility_for_attachment_status,
)


class EvidenceTransitionCommand(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    HIDE = "hide"
    REQUEST_REMOVAL = "request_removal"
    DENY_REMOVAL = "deny_removal"
    APPROVE_REMOVAL = "approve_removal"
    RESTORE = "restore"
    FORCE_REMOVE = "force_remove"


@dataclass(frozen=True, slots=True)
class EvidenceTransitionContext:
    actor_id: str
    actor_role: str | None = None
    room_id: str | None = None
    reason_code: IssueRequestEvidenceReasonCode | None = None
    review_reason: str | None = None
    internal_reason: str | None = None
    public_reason: str | None = None
    metadata: dict | None = None
    urgent: bool = False
    now: datetime | None = None


@dataclass(frozen=True, slots=True)
class EvidenceLifecycleEventDraft:
    event_type: IssueRequestAttachmentEventType
    request_id: str
    room_id: str | None
    evidence_id: str
    actor_id: str | None
    actor_role: str | None
    from_status: IssueRequestAttachmentStatus | None
    to_status: IssueRequestAttachmentStatus
    from_visibility: IssueRequestAttachmentVisibility | None
    to_visibility: IssueRequestAttachmentVisibility
    reason_code: IssueRequestEvidenceReasonCode | None
    internal_reason: str | None
    public_reason: str | None
    metadata: dict
    created_at: datetime


@dataclass(frozen=True, slots=True)
class EvidenceReasonRequirements:
    requires_reason_code: bool = False
    requires_review_reason: bool = False
    requires_public_reason: bool = False
    requires_internal_reason: bool = False


class EvidenceTransitionError(ValueError):
    def __init__(
        self,
        *,
        command: EvidenceTransitionCommand,
        current_status: IssueRequestAttachmentStatus,
        message: str,
    ) -> None:
        self.command = command
        self.current_status = current_status
        super().__init__(
            f"Evidence transition '{command.value}' is invalid from "
            f"'{current_status.value}': {message}"
        )


_ALLOWED_TRANSITIONS: dict[
    EvidenceTransitionCommand,
    dict[IssueRequestAttachmentStatus, IssueRequestAttachmentStatus],
] = {
    EvidenceTransitionCommand.APPROVE: {
        IssueRequestAttachmentStatus.PENDING_REVIEW: IssueRequestAttachmentStatus.APPROVED,
    },
    EvidenceTransitionCommand.REJECT: {
        IssueRequestAttachmentStatus.PENDING_REVIEW: IssueRequestAttachmentStatus.REJECTED,
    },
    EvidenceTransitionCommand.HIDE: {
        IssueRequestAttachmentStatus.PENDING_REVIEW: IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.APPROVED: IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED: IssueRequestAttachmentStatus.HIDDEN,
    },
    EvidenceTransitionCommand.REQUEST_REMOVAL: {
        IssueRequestAttachmentStatus.APPROVED: IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
    },
    EvidenceTransitionCommand.DENY_REMOVAL: {
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED: IssueRequestAttachmentStatus.APPROVED,
    },
    EvidenceTransitionCommand.APPROVE_REMOVAL: {
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED: IssueRequestAttachmentStatus.REMOVED,
    },
    EvidenceTransitionCommand.RESTORE: {
        IssueRequestAttachmentStatus.HIDDEN: IssueRequestAttachmentStatus.APPROVED,
    },
    EvidenceTransitionCommand.FORCE_REMOVE: {
        IssueRequestAttachmentStatus.APPROVED: IssueRequestAttachmentStatus.REMOVED,
        IssueRequestAttachmentStatus.HIDDEN: IssueRequestAttachmentStatus.REMOVED,
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED: IssueRequestAttachmentStatus.REMOVED,
    },
}

_REASON_REQUIREMENTS: dict[
    EvidenceTransitionCommand,
    EvidenceReasonRequirements,
] = {
    EvidenceTransitionCommand.APPROVE: EvidenceReasonRequirements(),
    EvidenceTransitionCommand.REJECT: EvidenceReasonRequirements(
        requires_review_reason=True,
    ),
    EvidenceTransitionCommand.HIDE: EvidenceReasonRequirements(
        requires_reason_code=True,
        requires_internal_reason=True,
    ),
    EvidenceTransitionCommand.REQUEST_REMOVAL: EvidenceReasonRequirements(
        requires_reason_code=True,
        requires_public_reason=True,
    ),
    EvidenceTransitionCommand.DENY_REMOVAL: EvidenceReasonRequirements(
        requires_public_reason=True,
    ),
    EvidenceTransitionCommand.APPROVE_REMOVAL: EvidenceReasonRequirements(
        requires_reason_code=True,
    ),
    EvidenceTransitionCommand.RESTORE: EvidenceReasonRequirements(
        requires_internal_reason=True,
    ),
    EvidenceTransitionCommand.FORCE_REMOVE: EvidenceReasonRequirements(
        requires_reason_code=True,
        requires_internal_reason=True,
    ),
}


def evidence_reason_requirements_for_command(
    command: EvidenceTransitionCommand,
) -> EvidenceReasonRequirements:
    return _REASON_REQUIREMENTS[command]


def apply_evidence_transition(
    *,
    attachment: IssueRequestAttachment,
    command: EvidenceTransitionCommand,
    context: EvidenceTransitionContext,
    record_event: Callable[[EvidenceLifecycleEventDraft], object],
) -> IssueRequestAttachment:
    current_status = IssueRequestAttachmentStatus(attachment.status)
    current_visibility = IssueRequestAttachmentVisibility(attachment.visibility)
    if not is_valid_attachment_state(
        status=current_status,
        visibility=current_visibility,
    ):
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message=(
                "current status and visibility are inconsistent "
                f"({current_status.value}/{current_visibility.value})."
            ),
        )
    _validate_actor(command=command, current_status=current_status, context=context)
    _validate_metadata(command=command, current_status=current_status, context=context)

    target_status = _target_status(command=command, current_status=current_status)
    now = context.now or datetime.now(UTC)

    attachment.status = target_status
    attachment.visibility = _visibility_for_transition(
        command=command,
        target_status=target_status,
    )
    _apply_metadata(
        attachment=attachment,
        command=command,
        context=context,
        now=now,
    )
    record_event(
        _event_draft_for_transition(
            attachment=attachment,
            command=command,
            context=context,
            created_at=now,
            from_status=current_status,
            to_status=target_status,
            from_visibility=current_visibility,
            to_visibility=IssueRequestAttachmentVisibility(attachment.visibility),
        )
    )
    return attachment


def _target_status(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
) -> IssueRequestAttachmentStatus:
    target_status = _ALLOWED_TRANSITIONS.get(command, {}).get(current_status)
    if target_status is None:
        allowed_sources = ", ".join(
            status.value for status in _ALLOWED_TRANSITIONS.get(command, {})
        )
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message=(
                "allowed source statuses are "
                f"{allowed_sources or 'none'}; requested source was "
                f"{current_status.value}."
            ),
        )
    return target_status


def _visibility_for_transition(
    *,
    command: EvidenceTransitionCommand,
    target_status: IssueRequestAttachmentStatus,
) -> IssueRequestAttachmentVisibility:
    if command == EvidenceTransitionCommand.REQUEST_REMOVAL:
        return IssueRequestAttachmentVisibility.PUBLIC
    return visibility_for_attachment_status(target_status)


def _validate_actor(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
    context: EvidenceTransitionContext,
) -> None:
    if not context.actor_id or not context.actor_id.strip():
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message="actor_id is required for evidence lifecycle transitions.",
        )


def _validate_metadata(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
    context: EvidenceTransitionContext,
) -> None:
    requirements = evidence_reason_requirements_for_command(command)
    if requirements.requires_review_reason and not _has_text(context.review_reason):
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message="review_reason is required when rejecting evidence.",
        )
    if requirements.requires_reason_code:
        _require_reason_code(command=command, current_status=current_status, context=context)
    if requirements.requires_public_reason:
        _require_public_reason(command=command, current_status=current_status, context=context)
    if requirements.requires_internal_reason:
        _require_internal_reason(
            command=command,
            current_status=current_status,
            context=context,
        )


def _apply_metadata(
    *,
    attachment: IssueRequestAttachment,
    command: EvidenceTransitionCommand,
    context: EvidenceTransitionContext,
    now: datetime,
) -> None:
    if command in {
        EvidenceTransitionCommand.APPROVE,
        EvidenceTransitionCommand.REJECT,
        EvidenceTransitionCommand.HIDE,
    }:
        attachment.reviewed_by_user_id = context.actor_id
        attachment.reviewed_at = now

    if command in {EvidenceTransitionCommand.APPROVE, EvidenceTransitionCommand.REJECT}:
        attachment.review_reason = _clean_text(context.review_reason)

    if context.reason_code is not None:
        attachment.removal_reason_code = context.reason_code
    if context.internal_reason is not None:
        attachment.internal_reason = _clean_text(context.internal_reason)
    if context.public_reason is not None:
        attachment.public_reason = _clean_text(context.public_reason)

    if command in {
        EvidenceTransitionCommand.APPROVE_REMOVAL,
        EvidenceTransitionCommand.FORCE_REMOVE,
    }:
        attachment.removed_at = now
        attachment.removed_by_user_id = context.actor_id
        if (
            attachment.storage_cleanup_status
            != IssueRequestStorageCleanupStatus.SCHEDULED
        ):
            attachment.storage_cleanup_status = IssueRequestStorageCleanupStatus.PENDING


def _event_draft_for_transition(
    *,
    attachment: IssueRequestAttachment,
    command: EvidenceTransitionCommand,
    context: EvidenceTransitionContext,
    created_at: datetime,
    from_status: IssueRequestAttachmentStatus,
    to_status: IssueRequestAttachmentStatus,
    from_visibility: IssueRequestAttachmentVisibility,
    to_visibility: IssueRequestAttachmentVisibility,
) -> EvidenceLifecycleEventDraft:
    if context.actor_id is None:
        raise AssertionError("validated transition context is missing actor_id")
    metadata = dict(context.metadata or {})
    if command in {
        EvidenceTransitionCommand.APPROVE_REMOVAL,
        EvidenceTransitionCommand.FORCE_REMOVE,
    }:
        metadata.update(
            {
                "removed_at": _datetime_metadata(attachment.removed_at),
                "removed_by_user_id": attachment.removed_by_user_id,
                "storage_cleanup_status": IssueRequestStorageCleanupStatus(
                    attachment.storage_cleanup_status
                ).value,
            }
        )
    return EvidenceLifecycleEventDraft(
        event_type=_event_type_for_command(command=command, context=context),
        request_id=attachment.issue_request_id,
        room_id=context.room_id,
        evidence_id=attachment.id,
        actor_id=context.actor_id,
        actor_role=_clean_text(context.actor_role),
        from_status=from_status,
        to_status=to_status,
        from_visibility=from_visibility,
        to_visibility=to_visibility,
        reason_code=context.reason_code,
        internal_reason=_clean_text(context.internal_reason),
        public_reason=_clean_text(context.public_reason),
        metadata=metadata,
        created_at=created_at,
    )


def _event_type_for_command(
    *,
    command: EvidenceTransitionCommand,
    context: EvidenceTransitionContext,
) -> IssueRequestAttachmentEventType:
    if command == EvidenceTransitionCommand.APPROVE:
        return IssueRequestAttachmentEventType.EVIDENCE_APPROVED
    if command == EvidenceTransitionCommand.REJECT:
        return IssueRequestAttachmentEventType.EVIDENCE_REJECTED
    if command == EvidenceTransitionCommand.HIDE:
        if context.urgent:
            return IssueRequestAttachmentEventType.EVIDENCE_EMERGENCY_HIDDEN
        return IssueRequestAttachmentEventType.EVIDENCE_HIDDEN
    if command == EvidenceTransitionCommand.REQUEST_REMOVAL:
        return IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_REQUESTED
    if command == EvidenceTransitionCommand.DENY_REMOVAL:
        return IssueRequestAttachmentEventType.EVIDENCE_REMOVAL_DENIED
    if command == EvidenceTransitionCommand.APPROVE_REMOVAL:
        return IssueRequestAttachmentEventType.EVIDENCE_REMOVED
    if command == EvidenceTransitionCommand.RESTORE:
        return IssueRequestAttachmentEventType.EVIDENCE_RESTORED
    if command == EvidenceTransitionCommand.FORCE_REMOVE:
        return IssueRequestAttachmentEventType.EVIDENCE_FORCE_REMOVED
    raise AssertionError(f"Unhandled evidence transition command: {command}")


def _datetime_metadata(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def _require_reason_code(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
    context: EvidenceTransitionContext,
) -> None:
    if context.reason_code is None:
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message="reason_code is required for this transition.",
        )


def _require_internal_reason(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
    context: EvidenceTransitionContext,
) -> None:
    if not _has_text(context.internal_reason):
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message="internal_reason is required for this transition.",
        )


def _require_public_reason(
    *,
    command: EvidenceTransitionCommand,
    current_status: IssueRequestAttachmentStatus,
    context: EvidenceTransitionContext,
) -> None:
    if not _has_text(context.public_reason):
        raise EvidenceTransitionError(
            command=command,
            current_status=current_status,
            message="public_reason is required for this transition.",
        )


def _has_text(value: str | None) -> bool:
    return bool(value and value.strip())


def _clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None
