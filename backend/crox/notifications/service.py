from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.issue_requests.models import IssueRequest
from crox.moderators.models import ModeratorInvitation, ModeratorInvitationStatus
from crox.notifications.models import Notification, NotificationType
from crox.notifications.repository import NotificationRepository
from crox.users.models import AccountStatus, ProfileContactRequest, User
from crox.users.repository import UserRepository


class NotificationService:
    def __init__(self, db: Session) -> None:
        self._repository = NotificationRepository(db)

    def list_for_user(
        self,
        *,
        user_id: str,
        limit: int,
        offset: int,
    ) -> tuple[list[Notification], int, int]:
        return self._repository.list_for_user(
            user_id=user_id,
            limit=limit,
            offset=offset,
        )

    def mark_read_for_user(
        self,
        *,
        notification_id: str,
        user_id: str,
    ) -> Notification:
        notification = self._repository.get_for_user(
            notification_id=notification_id,
            user_id=user_id,
        )
        if notification is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found.",
            )
        return self._repository.mark_read(notification)

    def mark_all_read_for_user(self, *, user_id: str) -> None:
        self._repository.mark_all_read(user_id=user_id)

    def notify_issue_request_submitted(self, *, issue_request: IssueRequest) -> None:
        self._repository.create(
            user_id=issue_request.creator_user_id,
            notification_type=NotificationType.ISSUE_REQUEST_SUBMITTED,
            title="Room request submitted",
            body=f"{issue_request.title} is waiting for moderator review.",
            href=f"/requests/{issue_request.id}",
            metadata_json={"issue_request_id": issue_request.id},
        )

    def notify_issue_request_reviewed(self, *, issue_request: IssueRequest) -> None:
        request_status = str(issue_request.status)
        if request_status == "approved":
            self._repository.create(
                user_id=issue_request.creator_user_id,
                notification_type=NotificationType.ISSUE_REQUEST_APPROVED,
                title="Room request approved",
                body=f"{issue_request.title} is now a public issue room.",
                href=f"/requests/{issue_request.id}",
                metadata_json={"issue_request_id": issue_request.id},
            )
            return

        if request_status == "rejected":
            reason = issue_request.review_reason or "Open the request for details."
            self._repository.create(
                user_id=issue_request.creator_user_id,
                notification_type=NotificationType.ISSUE_REQUEST_REJECTED,
                title="Room request rejected",
                body=f"{issue_request.title}: {reason}",
                href=f"/requests/{issue_request.id}",
                metadata_json={"issue_request_id": issue_request.id},
            )

    def notify_profile_contact_requested(
        self, *, contact_request: ProfileContactRequest, requester: User
    ) -> None:
        requester_name = _notification_actor_name(requester)
        self._repository.create(
            user_id=contact_request.recipient_user_id,
            notification_type=NotificationType.PROFILE_CONTACT_REQUESTED,
            title="New contact request",
            body=f"{requester_name} requested to connect with you.",
            href="/profile",
            metadata_json={"profile_contact_request_id": contact_request.id},
        )

    def notify_profile_followed(self, *, followed_user: User, follower: User) -> None:
        follower_name = _notification_actor_name(follower)
        follower_handle = follower.username or f"user-{follower.id[:8]}"
        self._repository.create(
            user_id=followed_user.id,
            notification_type=NotificationType.PROFILE_FOLLOWED,
            title="New follower",
            body=f"{follower_name} followed your public profile.",
            href=f"/profiles/{follower_handle}",
            metadata_json={"follower_user_id": follower.id},
        )

    def notify_user_restriction_changed(self, *, user: User) -> None:
        account_status = AccountStatus(user.account_status)
        if account_status == AccountStatus.ACTIVE:
            self._repository.create(
                user_id=user.id,
                notification_type=NotificationType.USER_RESTORED,
                title="Account restriction lifted",
                body="Your Crox account can post and interact again.",
                href="/settings",
                metadata_json={"account_status": account_status.value},
            )
            return

        if account_status == AccountStatus.SUSPENDED:
            until = (
                f" until {user.suspended_until.date().isoformat()}"
                if user.suspended_until is not None
                else ""
            )
            self._repository.create(
                user_id=user.id,
                notification_type=NotificationType.USER_SUSPENDED,
                title="Account suspended",
                body=f"Your Crox account is suspended{until}. Reason: {user.restriction_reason}.",
                href="/settings",
                metadata_json={
                    "account_status": account_status.value,
                    "suspended_until": user.suspended_until.isoformat()
                    if user.suspended_until is not None
                    else None,
                },
            )
            return

        self._repository.create(
            user_id=user.id,
            notification_type=NotificationType.USER_BANNED,
            title="Account banned",
            body=f"Your Crox account is banned from posting. Reason: {user.restriction_reason}.",
            href="/settings",
            metadata_json={"account_status": account_status.value},
        )

    def notify_moderator_access_assigned(
        self,
        *,
        user: User,
        role: str,
        state: str,
        district: str | None,
        topics: list[str],
        allowed_actions: list[str],
    ) -> None:
        place = f"{state} / {district}" if district else state
        topic_text = ", ".join(topics) if topics else "all topics"
        self._repository.create(
            user_id=user.id,
            notification_type=NotificationType.MODERATOR_ACCESS_ASSIGNED,
            title="Moderator access assigned",
            body=(
                f"You now have {role.replace('_', ' ')} access for {place} "
                f"covering {topic_text}."
            ),
            href="/moderation",
            metadata_json={
                "platform_role": role,
                "state": state,
                "district": district,
                "topics": topics,
                "allowed_actions": allowed_actions,
            },
        )

    def notify_moderator_invitation_received(
        self,
        *,
        invitation: ModeratorInvitation,
        invited_user: User,
    ) -> None:
        place = (
            f"{invitation.state} / {invitation.district}"
            if invitation.district
            else invitation.state
        )
        self._repository.create(
            user_id=invited_user.id,
            notification_type=NotificationType.MODERATOR_INVITATION_RECEIVED,
            title="Moderator invite received",
            body=(
                f"You were invited to moderate rooms for {place}. "
                "Review and accept the responsibility form."
            ),
            href=f"/moderator-invite/{invitation.token}",
            metadata_json={
                "moderator_invitation_id": invitation.id,
                "state": invitation.state,
                "district": invitation.district,
                "allowed_actions": invitation.allowed_actions,
            },
        )

    def notify_moderator_invitation_accepted(
        self,
        *,
        invitation: ModeratorInvitation,
    ) -> None:
        self._repository.create(
            user_id=invitation.invited_by_admin_id,
            notification_type=NotificationType.MODERATOR_INVITATION_ACCEPTED,
            title="Moderator invite accepted",
            body=(
                f"{invitation.email} accepted the moderator invite for "
                f"{invitation.state}. Review the request in admin."
            ),
            href="/admin",
            metadata_json={
                "moderator_invitation_id": invitation.id,
                "accepted_by_user_id": invitation.accepted_by_user_id,
                "state": invitation.state,
                "district": invitation.district,
            },
        )

    def notify_moderator_invitation_reviewed(
        self,
        *,
        invitation: ModeratorInvitation,
    ) -> None:
        target_user_id = invitation.accepted_by_user_id or invitation.invited_user_id
        if not target_user_id:
            return

        status_label = str(invitation.status).replace("_", " ")
        if invitation.status == ModeratorInvitationStatus.APPROVED:
            title = "Moderator invite approved"
            body = f"Your moderator access for {invitation.state} is active."
            href = "/moderation"
        elif invitation.status == ModeratorInvitationStatus.REJECTED:
            title = "Moderator invite rejected"
            body = (
                f"Your moderator invite for {invitation.state} was rejected. "
                f"Reason: {invitation.review_reason}."
            )
            href = "/profile"
        else:
            title = "Moderator invite cancelled"
            body = (
                f"Your moderator invite for {invitation.state} was cancelled. "
                f"Reason: {invitation.review_reason}."
            )
            href = "/profile"

        self._repository.create(
            user_id=target_user_id,
            notification_type=NotificationType.MODERATOR_INVITATION_REVIEWED,
            title=title,
            body=body,
            href=href,
            metadata_json={
                "moderator_invitation_id": invitation.id,
                "status": status_label,
                "state": invitation.state,
                "district": invitation.district,
            },
        )

    def notify_reported_content_hidden(
        self,
        *,
        user_id: str,
        target_type: str,
        target_id: str,
        issue_slug: str,
        issue_title: str,
        report_id: str,
        reason: str,
    ) -> None:
        content_labels = {
            "issue": ("issue room", "Your issue room was hidden", f"/issues/{issue_slug}"),
            "comment": (
                "comment",
                "Your comment was hidden",
                f"/issues/{issue_slug}#discussion",
            ),
            "video_update": (
                "clip",
                "Your clip was hidden",
                f"/issues/{issue_slug}#clips",
            ),
        }
        content_label, title, href = content_labels.get(
            target_type,
            ("content", "Your content was hidden", f"/issues/{issue_slug}"),
        )
        self._repository.create(
            user_id=user_id,
            notification_type=NotificationType.REPORTED_CONTENT_HIDDEN,
            title=title,
            body=(
                f"A moderator hid your {content_label} in \"{issue_title}\". "
                f"Reason: {reason}"
            ),
            href=href,
            metadata_json={
                "target_type": target_type,
                "target_id": target_id,
                "issue_slug": issue_slug,
                "issue_title": issue_title,
                "report_id": report_id,
                "reason": reason,
                "moderation_action": "hide",
            },
        )

    def notify_moderators_clip_report_escalated(
        self,
        *,
        creator_user_id: str,
        video_update_id: str,
        issue_slug: str,
        issue_title: str,
        reason: str,
        report_count: int,
    ) -> None:
        for reviewer in UserRepository(self._repository.db).list_reviewers():
            self._repository.create(
                user_id=reviewer.id,
                notification_type=NotificationType.MODERATION_REVIEW_NEEDED,
                title="Clip needs review",
                body=(
                    f"A live clip in \"{issue_title}\" has {report_count} "
                    f"public reports. Reason: {reason}"
                ),
                href="/moderation",
            metadata_json={
                "target_type": "video_update",
                    "target_id": video_update_id,
                    "creator_user_id": creator_user_id,
                    "issue_slug": issue_slug,
                    "issue_title": issue_title,
                    "reason": reason,
                    "report_count": report_count,
                },
            )


def _notification_actor_name(user: User) -> str:
    public_handle = user.username or f"user-{user.id[:8]}"
    if user.show_display_name_on_profile and user.display_name:
        return user.display_name
    return public_handle
