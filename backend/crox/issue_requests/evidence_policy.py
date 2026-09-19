from enum import StrEnum

from crox.authz.context import ActorContext
from crox.issue_requests.models import (
    IssueRequest,
    IssueRequestAttachment,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentVisibility,
    is_valid_attachment_state,
)
from crox.users.models import PlatformRole


class EvidenceAction(StrEnum):
    VIEW = "evidence.view"
    ADD = "evidence.add"
    EDIT_UNAPPROVED = "evidence.edit_unapproved"
    DELETE_UNAPPROVED = "evidence.delete_unapproved"
    REVIEW = "evidence.review"
    APPROVE = "evidence.approve"
    REJECT = "evidence.reject"
    HIDE = "evidence.hide"
    REQUEST_REMOVAL = "evidence.request_removal"
    APPROVE_REMOVAL = "evidence.approve_removal"
    DENY_REMOVAL = "evidence.deny_removal"
    RESTORE = "evidence.restore"
    EMERGENCY_REMOVE = "evidence.emergency_remove"


_ACTION_ORDER: tuple[EvidenceAction, ...] = (
    EvidenceAction.VIEW,
    EvidenceAction.ADD,
    EvidenceAction.EDIT_UNAPPROVED,
    EvidenceAction.DELETE_UNAPPROVED,
    EvidenceAction.REVIEW,
    EvidenceAction.APPROVE,
    EvidenceAction.REJECT,
    EvidenceAction.HIDE,
    EvidenceAction.REQUEST_REMOVAL,
    EvidenceAction.APPROVE_REMOVAL,
    EvidenceAction.DENY_REMOVAL,
    EvidenceAction.RESTORE,
    EvidenceAction.EMERGENCY_REMOVE,
)

_ADMIN_ROLES = {PlatformRole.ADMIN, PlatformRole.SUPER_ADMIN}
_MODERATION_ROLES = {
    PlatformRole.MODERATOR,
    PlatformRole.SUPER_MODERATOR,
    PlatformRole.ADMIN,
    PlatformRole.SUPER_ADMIN,
}
_SUPER_MODERATION_ROLES = {
    PlatformRole.SUPER_MODERATOR,
    PlatformRole.ADMIN,
    PlatformRole.SUPER_ADMIN,
}
_PUBLIC_EVIDENCE_STATUSES = {
    IssueRequestAttachmentStatus.APPROVED,
    IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
}


def allowed_evidence_actions(
    *,
    actor: ActorContext | None,
    issue_request: IssueRequest,
    attachment: IssueRequestAttachment | None = None,
    can_review_scope: bool = False,
    can_restore_public_suppressed_hidden: bool = False,
) -> tuple[EvidenceAction, ...]:
    actions: set[EvidenceAction] = set()

    if attachment is None:
        if _actor_can_participate(actor) and _is_request_creator(
            actor=actor,
            issue_request=issue_request,
        ):
            actions.add(EvidenceAction.ADD)
        return _ordered_actions(actions)

    status = IssueRequestAttachmentStatus(attachment.status)
    visibility = IssueRequestAttachmentVisibility(attachment.visibility)
    if not is_valid_attachment_state(status=status, visibility=visibility):
        return _ordered_actions(actions)
    if status == IssueRequestAttachmentStatus.CANCELLED:
        return _ordered_actions(actions)

    if _is_publicly_visible(status=status, visibility=visibility):
        actions.add(EvidenceAction.VIEW)

    if not _actor_can_participate(actor):
        return _ordered_actions(actions)

    is_owner = _is_attachment_owner(actor=actor, attachment=attachment)
    is_request_creator = _is_request_creator(actor=actor, issue_request=issue_request)
    is_admin = _is_admin(actor)
    is_moderator_in_scope = _is_moderator_in_scope(
        actor=actor,
        can_review_scope=can_review_scope,
    )
    is_super_moderator_in_scope = _is_super_moderator_in_scope(
        actor=actor,
        can_review_scope=can_review_scope,
    )

    if is_owner or is_request_creator or is_moderator_in_scope or is_admin:
        actions.add(EvidenceAction.VIEW)

    if is_owner and status == IssueRequestAttachmentStatus.PENDING_REVIEW:
        actions.update(
            {
                EvidenceAction.EDIT_UNAPPROVED,
                EvidenceAction.DELETE_UNAPPROVED,
            }
        )

    if (
        is_owner
        and status == IssueRequestAttachmentStatus.APPROVED
        and visibility == IssueRequestAttachmentVisibility.PUBLIC
    ):
        actions.add(EvidenceAction.REQUEST_REMOVAL)

    if is_moderator_in_scope:
        _add_moderation_actions(actions=actions, status=status, visibility=visibility)

    if is_super_moderator_in_scope:
        _add_super_moderation_actions(
            actions=actions,
            status=status,
            can_restore_public_suppressed_hidden=can_restore_public_suppressed_hidden,
        )

    if is_admin:
        _add_admin_actions(
            actions=actions,
            status=status,
            visibility=visibility,
            can_restore_public_suppressed_hidden=can_restore_public_suppressed_hidden,
        )

    return _ordered_actions(actions)


def allowed_evidence_action_values(
    *,
    actor: ActorContext | None,
    issue_request: IssueRequest,
    attachment: IssueRequestAttachment | None = None,
    can_review_scope: bool = False,
    can_restore_public_suppressed_hidden: bool = False,
) -> list[str]:
    return [
        action.value
        for action in allowed_evidence_actions(
            actor=actor,
            issue_request=issue_request,
            attachment=attachment,
            can_review_scope=can_review_scope,
            can_restore_public_suppressed_hidden=can_restore_public_suppressed_hidden,
        )
    ]


def _add_moderation_actions(
    *,
    actions: set[EvidenceAction],
    status: IssueRequestAttachmentStatus,
    visibility: IssueRequestAttachmentVisibility,
) -> None:
    if status == IssueRequestAttachmentStatus.PENDING_REVIEW:
        actions.update(
            {
                EvidenceAction.REVIEW,
                EvidenceAction.APPROVE,
                EvidenceAction.REJECT,
                EvidenceAction.HIDE,
            }
        )
        return

    if status == IssueRequestAttachmentStatus.APPROVED:
        actions.add(EvidenceAction.HIDE)
        return

    if (
        status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED
        and visibility == IssueRequestAttachmentVisibility.PUBLIC
    ):
        actions.add(EvidenceAction.HIDE)


def _add_super_moderation_actions(
    *,
    actions: set[EvidenceAction],
    status: IssueRequestAttachmentStatus,
    can_restore_public_suppressed_hidden: bool,
) -> None:
    if status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED:
        actions.update(
            {
                EvidenceAction.APPROVE_REMOVAL,
                EvidenceAction.DENY_REMOVAL,
            }
        )
        return

    if (
        status == IssueRequestAttachmentStatus.HIDDEN
        and can_restore_public_suppressed_hidden
    ):
        actions.add(EvidenceAction.RESTORE)


def _add_admin_actions(
    *,
    actions: set[EvidenceAction],
    status: IssueRequestAttachmentStatus,
    visibility: IssueRequestAttachmentVisibility,
    can_restore_public_suppressed_hidden: bool,
) -> None:
    if status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED:
        actions.update(
            {
                EvidenceAction.APPROVE_REMOVAL,
                EvidenceAction.DENY_REMOVAL,
            }
        )

    if (
        status == IssueRequestAttachmentStatus.HIDDEN
        and can_restore_public_suppressed_hidden
    ):
        actions.add(EvidenceAction.RESTORE)

    if status in {
        IssueRequestAttachmentStatus.APPROVED,
        IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
    }:
        actions.add(EvidenceAction.EMERGENCY_REMOVE)

    if (
        status == IssueRequestAttachmentStatus.REMOVAL_REQUESTED
        and visibility == IssueRequestAttachmentVisibility.PUBLIC
    ):
        actions.add(EvidenceAction.HIDE)


def _actor_can_participate(actor: ActorContext | None) -> bool:
    return actor is not None and actor.is_active and not actor.is_banned


def _is_request_creator(
    *,
    actor: ActorContext | None,
    issue_request: IssueRequest,
) -> bool:
    return actor is not None and actor.user_id == issue_request.creator_user_id


def _is_attachment_owner(
    *,
    actor: ActorContext | None,
    attachment: IssueRequestAttachment,
) -> bool:
    return actor is not None and actor.user_id == attachment.uploader_user_id


def _is_admin(actor: ActorContext | None) -> bool:
    return actor is not None and PlatformRole(actor.platform_role) in _ADMIN_ROLES


def _is_moderator_in_scope(
    *,
    actor: ActorContext | None,
    can_review_scope: bool,
) -> bool:
    if actor is None:
        return False
    actor_role = PlatformRole(actor.platform_role)
    return actor_role in _MODERATION_ROLES and (_is_admin(actor) or can_review_scope)


def _is_super_moderator_in_scope(
    *,
    actor: ActorContext | None,
    can_review_scope: bool,
) -> bool:
    if actor is None:
        return False
    actor_role = PlatformRole(actor.platform_role)
    return actor_role in _SUPER_MODERATION_ROLES and (
        _is_admin(actor) or can_review_scope
    )


def _is_publicly_visible(
    *,
    status: IssueRequestAttachmentStatus,
    visibility: IssueRequestAttachmentVisibility,
) -> bool:
    return (
        status in _PUBLIC_EVIDENCE_STATUSES
        and visibility == IssueRequestAttachmentVisibility.PUBLIC
    )


def _ordered_actions(actions: set[EvidenceAction]) -> tuple[EvidenceAction, ...]:
    return tuple(action for action in _ACTION_ORDER if action in actions)
