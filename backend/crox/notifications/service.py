from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from crox.issue_requests.models import IssueRequest
from crox.notifications.models import Notification, NotificationType
from crox.notifications.repository import NotificationRepository
from crox.users.models import AccountStatus, ProfileContactRequest, User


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
            title="Issue request submitted",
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
                title="Issue request approved",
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
                title="Issue request rejected",
                body=f"{issue_request.title}: {reason}",
                href=f"/requests/{issue_request.id}",
                metadata_json={"issue_request_id": issue_request.id},
            )

    def notify_profile_contact_requested(
        self, *, contact_request: ProfileContactRequest, requester: User
    ) -> None:
        requester_name = requester.display_name or requester.username or "A Crox user"
        self._repository.create(
            user_id=contact_request.recipient_user_id,
            notification_type=NotificationType.PROFILE_CONTACT_REQUESTED,
            title="New contact request",
            body=f"{requester_name} requested to connect with you.",
            href="/profile",
            metadata_json={"profile_contact_request_id": contact_request.id},
        )

    def notify_profile_followed(self, *, followed_user: User, follower: User) -> None:
        follower_name = follower.display_name or follower.username or "A Crox user"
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
