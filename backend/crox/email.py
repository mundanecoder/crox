from dataclasses import dataclass
from email.message import EmailMessage
from html import escape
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
        logo_url = f"{self.settings.frontend_base_url.rstrip('/')}/croxz-logo.svg"
        district = invitation.district or "All districts"
        topics = _format_list(invitation.topics or [], fallback="All topics")
        actions = _format_list(
            [_moderator_action_label(action) for action in invitation.allowed_actions or []],
            fallback="Assigned moderator actions",
        )
        message = EmailMessage()
        message["From"] = self.settings.smtp_from_email
        message["To"] = invitation.email
        message["Subject"] = "You are invited to moderate Croxz"
        message.set_content(
            _moderator_invite_text(
                invite_url=invite_url,
                state=invitation.state,
                district=district,
                topics=topics,
                actions=actions,
            )
        )
        message.add_alternative(
            _moderator_invite_html(
                invite_url=invite_url,
                logo_url=logo_url,
                state=invitation.state,
                district=district,
                topics=topics,
                actions=actions,
            ),
            subtype="html",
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


def _moderator_invite_text(
    *,
    invite_url: str,
    state: str,
    district: str,
    topics: str,
    actions: str,
) -> str:
    return "\n".join(
        [
            "Croxz moderator invitation",
            "",
            "You have been invited to help moderate Croxz rooms.",
            "This access is scoped and starts only after you accept the invite and an admin approves it.",
            "",
            f"State: {state}",
            f"District: {district}",
            f"Topics: {topics}",
            f"Actions: {actions}",
            "",
            "Accept the invitation:",
            invite_url,
            "",
            "If you did not expect this invitation, you can ignore this email.",
        ]
    )


def _moderator_invite_html(
    *,
    invite_url: str,
    logo_url: str,
    state: str,
    district: str,
    topics: str,
    actions: str,
) -> str:
    escaped_invite_url = escape(invite_url, quote=True)
    return f"""\
<!doctype html>
<html>
  <body style="margin:0;background:#f6f8f7;color:#111827;font-family:Inter,Arial,sans-serif;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f6f8f7;padding:32px 16px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#ffffff;border:1px solid #dfe7e3;border-radius:18px;overflow:hidden;">
            <tr>
              <td style="padding:28px 28px 18px;">
                <img src="{escape(logo_url, quote=True)}" width="116" alt="Croxz" style="display:block;border:0;margin-bottom:28px;" />
                <p style="margin:0 0 10px;color:#00a76f;font-size:12px;font-weight:800;letter-spacing:0.14em;text-transform:uppercase;">Moderator invite</p>
                <h1 style="margin:0;color:#111827;font-family:Georgia,'Times New Roman',serif;font-size:32px;line-height:1.08;">Help keep Croxz rooms useful and accountable.</h1>
                <p style="margin:16px 0 0;color:#53605b;font-size:15px;line-height:1.6;">You have been invited to moderate Croxz rooms. Access is scoped to the area below and starts only after you accept this invite and an admin approves it.</p>
              </td>
            </tr>
            <tr>
              <td style="padding:0 28px 8px;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #dfe7e3;border-radius:14px;background:#f9fbfa;">
                  <tr>
                    <td style="padding:16px;border-bottom:1px solid #dfe7e3;">
                      <p style="margin:0;color:#6b7280;font-size:11px;font-weight:800;letter-spacing:0.12em;text-transform:uppercase;">State</p>
                      <p style="margin:5px 0 0;color:#111827;font-size:15px;font-weight:700;">{escape(state)}</p>
                    </td>
                  </tr>
                  <tr>
                    <td style="padding:16px;border-bottom:1px solid #dfe7e3;">
                      <p style="margin:0;color:#6b7280;font-size:11px;font-weight:800;letter-spacing:0.12em;text-transform:uppercase;">District</p>
                      <p style="margin:5px 0 0;color:#111827;font-size:15px;font-weight:700;">{escape(district)}</p>
                    </td>
                  </tr>
                  <tr>
                    <td style="padding:16px;border-bottom:1px solid #dfe7e3;">
                      <p style="margin:0;color:#6b7280;font-size:11px;font-weight:800;letter-spacing:0.12em;text-transform:uppercase;">Topics</p>
                      <p style="margin:5px 0 0;color:#111827;font-size:15px;font-weight:700;">{escape(topics)}</p>
                    </td>
                  </tr>
                  <tr>
                    <td style="padding:16px;">
                      <p style="margin:0;color:#6b7280;font-size:11px;font-weight:800;letter-spacing:0.12em;text-transform:uppercase;">Actions</p>
                      <p style="margin:5px 0 0;color:#111827;font-size:15px;font-weight:700;">{escape(actions)}</p>
                    </td>
                  </tr>
                </table>
              </td>
            </tr>
            <tr>
              <td style="padding:20px 28px 30px;">
                <a href="{escaped_invite_url}" style="display:block;border-radius:12px;background:#00a76f;color:#ffffff;font-size:15px;font-weight:800;line-height:48px;text-align:center;text-decoration:none;">Accept moderator invite</a>
                <p style="margin:18px 0 0;color:#6b7280;font-size:12px;line-height:1.6;">If the button does not work, copy and paste this link into your browser:</p>
                <p style="margin:6px 0 0;word-break:break-all;color:#00a76f;font-size:12px;line-height:1.5;">{escaped_invite_url}</p>
              </td>
            </tr>
          </table>
          <p style="max-width:560px;margin:16px auto 0;color:#7b8581;font-size:12px;line-height:1.5;">If you did not expect this invitation, you can ignore this email.</p>
        </td>
      </tr>
    </table>
  </body>
</html>
"""


def _format_list(values: list[str], *, fallback: str) -> str:
    cleaned = [value.strip() for value in values if value.strip()]
    return ", ".join(cleaned) if cleaned else fallback


def _moderator_action_label(action: str) -> str:
    labels = {
        "create_issue_requests": "Create room requests",
        "review_issue_requests": "Review room requests",
    }
    return labels.get(action, action.replace("_", " ").title())
