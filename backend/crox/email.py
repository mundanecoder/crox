from dataclasses import dataclass
from email.message import EmailMessage
import smtplib

from crox.core.config import Settings
from crox.moderators.models import ModeratorInvitation


class EmailSender:
    def send_moderator_invite(self, invitation: ModeratorInvitation) -> bool:
        raise NotImplementedError


@dataclass(frozen=True)
class SmtpEmailSender(EmailSender):
    settings: Settings

    def send_moderator_invite(self, invitation: ModeratorInvitation) -> bool:
        if not self.settings.smtp_host or not self.settings.smtp_from_email:
            return False

        invite_url = (
            f"{self.settings.frontend_base_url.rstrip('/')}"
            f"/moderator-invite/{invitation.token}"
        )
        message = EmailMessage()
        message["From"] = self.settings.smtp_from_email
        message["To"] = invitation.email
        message["Subject"] = "Crox moderator invitation"
        message.set_content(
            "\n".join(
                [
                    "You have been invited to moderate Crox issue rooms.",
                    "",
                    f"Assigned state: {invitation.state}",
                    f"Assigned district: {invitation.district or 'All districts'}",
                    "",
                    "Open this link to accept the invitation:",
                    invite_url,
                    "",
                    "If you did not expect this invitation, ignore this email.",
                ]
            )
        )

        with smtplib.SMTP(
            self.settings.smtp_host,
            self.settings.smtp_port,
            timeout=10,
        ) as smtp:
            if self.settings.smtp_starttls:
                smtp.starttls()
            if self.settings.smtp_username and self.settings.smtp_password:
                smtp.login(
                    self.settings.smtp_username,
                    self.settings.smtp_password,
                )
            smtp.send_message(message)
        return True


def create_email_sender(settings: Settings) -> EmailSender:
    return SmtpEmailSender(settings)
