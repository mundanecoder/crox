from crox.authz.context import ActorContext
from crox.issue_requests.evidence_policy import (
    EvidenceAction,
    allowed_evidence_actions,
    allowed_evidence_action_values,
)
from crox.issue_requests.models import (
    IssueRequest,
    IssueRequestAttachment,
    IssueRequestAttachmentStatus,
    IssueRequestAttachmentType,
    IssueRequestAttachmentVisibility,
)
from crox.users.models import PlatformRole


def _actor(
    user_id: str,
    role: PlatformRole = PlatformRole.NORMAL_USER,
) -> ActorContext:
    return ActorContext(
        user_id=user_id,
        clerk_user_id=f"clerk_{user_id}",
        platform_role=role,
    )


def _issue_request(creator_user_id: str = "requester") -> IssueRequest:
    return IssueRequest(
        id="request_1",
        creator_user_id=creator_user_id,
        title="Water logging",
        description="Road is blocked after rain.",
        topic="roads",
        scope="state",
        state="Assam",
        location="Guwahati",
    )


def _attachment(
    *,
    uploader_user_id: str = "requester",
    status: IssueRequestAttachmentStatus = IssueRequestAttachmentStatus.PENDING_REVIEW,
    visibility: IssueRequestAttachmentVisibility = IssueRequestAttachmentVisibility.PRIVATE,
) -> IssueRequestAttachment:
    return IssueRequestAttachment(
        id="evidence_1",
        issue_request_id="request_1",
        uploader_user_id=uploader_user_id,
        attachment_type=IssueRequestAttachmentType.IMAGE.value,
        file_name="evidence.jpg",
        content_type="image/jpeg",
        size_bytes=123,
        storage_key="issue-requests/request_1/evidence.jpg",
        status=status.value,
        visibility=visibility.value,
    )


def _actions(
    *,
    actor: ActorContext | None,
    issue_request: IssueRequest | None = None,
    attachment: IssueRequestAttachment | None = None,
    can_review_scope: bool = False,
    can_restore_public_suppressed_hidden: bool = False,
) -> set[EvidenceAction]:
    return set(
        allowed_evidence_actions(
            actor=actor,
            issue_request=issue_request or _issue_request(),
            attachment=attachment,
            can_review_scope=can_review_scope,
            can_restore_public_suppressed_hidden=can_restore_public_suppressed_hidden,
        )
    )


def test_requester_can_add_evidence_to_own_request() -> None:
    assert _actions(actor=_actor("requester"), attachment=None) == {
        EvidenceAction.ADD,
    }


def test_requester_can_edit_and_delete_own_pending_evidence() -> None:
    actions = _actions(
        actor=_actor("requester"),
        attachment=_attachment(),
    )

    assert {
        EvidenceAction.VIEW,
        EvidenceAction.EDIT_UNAPPROVED,
        EvidenceAction.DELETE_UNAPPROVED,
    }.issubset(actions)
    assert EvidenceAction.APPROVE not in actions
    assert EvidenceAction.REJECT not in actions
    assert EvidenceAction.HIDE not in actions


def test_requester_cannot_edit_or_delete_another_users_pending_evidence() -> None:
    actions = _actions(
        actor=_actor("other_user"),
        attachment=_attachment(),
    )

    assert EvidenceAction.VIEW not in actions
    assert EvidenceAction.EDIT_UNAPPROVED not in actions
    assert EvidenceAction.DELETE_UNAPPROVED not in actions


def test_requester_can_request_removal_of_own_approved_evidence() -> None:
    actions = _actions(
        actor=_actor("requester"),
        attachment=_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        ),
    )

    assert EvidenceAction.VIEW in actions
    assert EvidenceAction.REQUEST_REMOVAL in actions
    assert EvidenceAction.EDIT_UNAPPROVED not in actions
    assert EvidenceAction.DELETE_UNAPPROVED not in actions


def test_public_viewer_can_only_view_public_evidence() -> None:
    visible_statuses = [
        IssueRequestAttachmentStatus.APPROVED,
        IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
    ]
    hidden_statuses = [
        IssueRequestAttachmentStatus.PENDING_REVIEW,
        IssueRequestAttachmentStatus.REJECTED,
        IssueRequestAttachmentStatus.HIDDEN,
        IssueRequestAttachmentStatus.REMOVED,
        IssueRequestAttachmentStatus.CANCELLED,
    ]

    for status in visible_statuses:
        assert _actions(
            actor=None,
            attachment=_attachment(
                status=status,
                visibility=IssueRequestAttachmentVisibility.PUBLIC,
            ),
        ) == {EvidenceAction.VIEW}

    for status in hidden_statuses:
        visibility = IssueRequestAttachmentVisibility.HIDDEN
        if status in {
            IssueRequestAttachmentStatus.PENDING_REVIEW,
            IssueRequestAttachmentStatus.REJECTED,
        }:
            visibility = IssueRequestAttachmentVisibility.PRIVATE
        assert _actions(
            actor=None,
            attachment=_attachment(status=status, visibility=visibility),
        ) == set()


def test_moderator_without_scope_gets_no_review_actions() -> None:
    actions = _actions(
        actor=_actor("moderator", PlatformRole.MODERATOR),
        attachment=_attachment(uploader_user_id="other_user"),
        can_review_scope=False,
    )

    assert EvidenceAction.REVIEW not in actions
    assert EvidenceAction.APPROVE not in actions
    assert EvidenceAction.REJECT not in actions
    assert EvidenceAction.HIDE not in actions


def test_moderator_in_scope_can_review_pending_evidence() -> None:
    actions = _actions(
        actor=_actor("moderator", PlatformRole.MODERATOR),
        attachment=_attachment(uploader_user_id="other_user"),
        can_review_scope=True,
    )

    assert {
        EvidenceAction.VIEW,
        EvidenceAction.REVIEW,
        EvidenceAction.APPROVE,
        EvidenceAction.REJECT,
        EvidenceAction.HIDE,
    }.issubset(actions)
    assert EvidenceAction.APPROVE_REMOVAL not in actions
    assert EvidenceAction.DENY_REMOVAL not in actions
    assert EvidenceAction.RESTORE not in actions
    assert EvidenceAction.EMERGENCY_REMOVE not in actions


def test_moderator_in_scope_can_hide_but_not_request_removal_or_remove() -> None:
    actions = _actions(
        actor=_actor("moderator", PlatformRole.MODERATOR),
        attachment=_attachment(
            uploader_user_id="other_user",
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        ),
        can_review_scope=True,
    )

    assert EvidenceAction.HIDE in actions
    assert EvidenceAction.REQUEST_REMOVAL not in actions
    assert EvidenceAction.APPROVE_REMOVAL not in actions
    assert EvidenceAction.EMERGENCY_REMOVE not in actions


def test_super_moderator_in_scope_can_resolve_removal_requests() -> None:
    actions = _actions(
        actor=_actor("super", PlatformRole.SUPER_MODERATOR),
        attachment=_attachment(
            uploader_user_id="other_user",
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        ),
        can_review_scope=True,
    )

    assert EvidenceAction.APPROVE_REMOVAL in actions
    assert EvidenceAction.DENY_REMOVAL in actions
    assert EvidenceAction.EMERGENCY_REMOVE not in actions


def test_super_moderator_requires_scope_for_super_actions() -> None:
    actions = _actions(
        actor=_actor("super", PlatformRole.SUPER_MODERATOR),
        attachment=_attachment(
            uploader_user_id="other_user",
            status=IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            visibility=IssueRequestAttachmentVisibility.PUBLIC,
        ),
        can_review_scope=False,
    )

    assert EvidenceAction.APPROVE_REMOVAL not in actions
    assert EvidenceAction.DENY_REMOVAL not in actions
    assert EvidenceAction.HIDE not in actions


def test_super_moderator_in_scope_cannot_restore_hidden_evidence_without_lineage() -> None:
    actions = _actions(
        actor=_actor("super", PlatformRole.SUPER_MODERATOR),
        attachment=_attachment(
            uploader_user_id="other_user",
            status=IssueRequestAttachmentStatus.HIDDEN,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
        ),
        can_review_scope=True,
    )

    assert EvidenceAction.RESTORE not in actions
    assert EvidenceAction.EMERGENCY_REMOVE not in actions


def test_super_moderator_in_scope_can_restore_public_suppressed_hidden_evidence() -> None:
    actions = _actions(
        actor=_actor("super", PlatformRole.SUPER_MODERATOR),
        attachment=_attachment(
            uploader_user_id="other_user",
            status=IssueRequestAttachmentStatus.HIDDEN,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
        ),
        can_review_scope=True,
        can_restore_public_suppressed_hidden=True,
    )

    assert EvidenceAction.RESTORE in actions
    assert EvidenceAction.EMERGENCY_REMOVE not in actions


def test_admin_restore_action_requires_public_suppression_lineage() -> None:
    admin = _actor("admin", PlatformRole.ADMIN)
    attachment = _attachment(
        uploader_user_id="other_user",
        status=IssueRequestAttachmentStatus.HIDDEN,
        visibility=IssueRequestAttachmentVisibility.HIDDEN,
    )

    assert EvidenceAction.RESTORE not in _actions(actor=admin, attachment=attachment)
    assert EvidenceAction.RESTORE in _actions(
        actor=admin,
        attachment=attachment,
        can_restore_public_suppressed_hidden=True,
    )


def test_admin_can_emergency_remove_only_supported_statuses() -> None:
    admin = _actor("admin", PlatformRole.ADMIN)

    for status, visibility in [
        (
            IssueRequestAttachmentStatus.APPROVED,
            IssueRequestAttachmentVisibility.PUBLIC,
        ),
        (
            IssueRequestAttachmentStatus.REMOVAL_REQUESTED,
            IssueRequestAttachmentVisibility.PUBLIC,
        ),
        (
            IssueRequestAttachmentStatus.HIDDEN,
            IssueRequestAttachmentVisibility.HIDDEN,
        ),
    ]:
        assert EvidenceAction.EMERGENCY_REMOVE in _actions(
            actor=admin,
            attachment=_attachment(
                uploader_user_id="other_user",
                status=status,
                visibility=visibility,
            ),
        )

    for status, visibility in [
        (
            IssueRequestAttachmentStatus.PENDING_REVIEW,
            IssueRequestAttachmentVisibility.PRIVATE,
        ),
        (
            IssueRequestAttachmentStatus.REJECTED,
            IssueRequestAttachmentVisibility.PRIVATE,
        ),
        (
            IssueRequestAttachmentStatus.REMOVED,
            IssueRequestAttachmentVisibility.HIDDEN,
        ),
    ]:
        assert EvidenceAction.EMERGENCY_REMOVE not in _actions(
            actor=admin,
            attachment=_attachment(
                uploader_user_id="other_user",
                status=status,
                visibility=visibility,
            ),
        )


def test_removed_evidence_has_no_lifecycle_actions_for_requester() -> None:
    actions = _actions(
        actor=_actor("requester"),
        attachment=_attachment(
            status=IssueRequestAttachmentStatus.REMOVED,
            visibility=IssueRequestAttachmentVisibility.HIDDEN,
        ),
    )

    assert actions == {EvidenceAction.VIEW}


def test_cancelled_evidence_has_no_actions_for_any_actor() -> None:
    attachment = _attachment(
        status=IssueRequestAttachmentStatus.CANCELLED,
        visibility=IssueRequestAttachmentVisibility.HIDDEN,
    )

    actors = [
        _actor("requester"),
        _actor("moderator", PlatformRole.MODERATOR),
        _actor("super", PlatformRole.SUPER_MODERATOR),
        _actor("admin", PlatformRole.ADMIN),
        None,
    ]
    for actor in actors:
        with_actor_scope = actor is not None and actor.platform_role in {
            PlatformRole.MODERATOR,
            PlatformRole.SUPER_MODERATOR,
        }
        assert (
            _actions(
                actor=actor,
                attachment=attachment,
                can_review_scope=with_actor_scope,
            )
            == set()
        )


def test_invalid_status_visibility_pair_grants_no_item_actions() -> None:
    actions = _actions(
        actor=_actor("requester"),
        attachment=_attachment(
            status=IssueRequestAttachmentStatus.APPROVED,
            visibility=IssueRequestAttachmentVisibility.PRIVATE,
        ),
    )

    assert actions == set()


def test_action_values_are_deterministic() -> None:
    values = allowed_evidence_action_values(
        actor=_actor("moderator", PlatformRole.MODERATOR),
        issue_request=_issue_request(),
        attachment=_attachment(uploader_user_id="other_user"),
        can_review_scope=True,
    )

    assert values == [
        "evidence.view",
        "evidence.review",
        "evidence.approve",
        "evidence.reject",
        "evidence.hide",
    ]
