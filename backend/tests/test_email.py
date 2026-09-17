import unittest
from email.message import EmailMessage
from unittest.mock import patch

from crox.core.config import Settings
from crox.email import SmtpEmailSender
from crox.moderators.models import ModeratorInvitation


class FakeSmtp:
    sent_messages: list[EmailMessage] = []
    login_calls: list[tuple[str, str]] = []
    starttls_called = False

    def __init__(self, host: str, port: int, timeout: int) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout

    def __enter__(self) -> "FakeSmtp":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def starttls(self) -> None:
        FakeSmtp.starttls_called = True

    def login(self, username: str, password: str) -> None:
        FakeSmtp.login_calls.append((username, password))

    def send_message(self, message: EmailMessage) -> None:
        FakeSmtp.sent_messages.append(message)


class EmailTemplateTest(unittest.TestCase):
    def setUp(self) -> None:
        FakeSmtp.sent_messages = []
        FakeSmtp.login_calls = []
        FakeSmtp.starttls_called = False

    def test_moderator_invite_email_has_branded_html_and_plain_text(self) -> None:
        sender = SmtpEmailSender(
            Settings(
                frontend_base_url="https://try.croxz.in",
                smtp_host="smtp.zoho.in",
                smtp_port=587,
                smtp_username="noreply@croxz.in",
                smtp_password="app-password",
                smtp_from_email="noreply@croxz.in",
                smtp_starttls=True,
            )
        )
        invitation = ModeratorInvitation(
            token="invite-token",
            email="citizen@example.com",
            invited_by_admin_id="admin-id",
            state="Assam",
            district="Barpeta",
            topics=["roads", "health"],
            allowed_actions=["create_issue_requests", "review_issue_requests"],
            invitation_reason="Trusted local context.",
        )

        with patch("crox.email.smtplib.SMTP", FakeSmtp):
            sent = sender.send_moderator_invite(invitation)

        self.assertTrue(sent)
        self.assertTrue(FakeSmtp.starttls_called)
        self.assertEqual(FakeSmtp.login_calls, [("noreply@croxz.in", "app-password")])
        self.assertEqual(len(FakeSmtp.sent_messages), 1)

        message = FakeSmtp.sent_messages[0]
        self.assertEqual(message["Subject"], "You are invited to moderate Croxz")
        self.assertEqual(message["To"], "citizen@example.com")

        text_body = message.get_body(("plain",)).get_content()
        html_body = message.get_body(("html",)).get_content()

        self.assertIn("Croxz moderator invitation", text_body)
        self.assertIn("https://try.croxz.in/moderator-invite/invite-token", text_body)
        self.assertIn("State: Assam", text_body)
        self.assertIn("District: Barpeta", text_body)
        self.assertIn("Create room requests, Review room requests", text_body)

        self.assertIn("https://try.croxz.in/croxz-logo.svg", html_body)
        self.assertIn("Accept moderator invite", html_body)
        self.assertIn("roads, health", html_body)


if __name__ == "__main__":
    unittest.main()
