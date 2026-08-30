from typing import Any
import json

from svix.webhooks import Webhook, WebhookVerificationError


def verify_clerk_webhook(
    *,
    payload: bytes,
    headers: dict[str, str],
    webhook_secret: str | None,
) -> dict[str, Any]:
    if not webhook_secret:
        raise WebhookVerificationError("CLERK_WEBHOOK_SECRET is required.")

    Webhook(webhook_secret).verify(payload, headers)
    try:
        event = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise WebhookVerificationError("Invalid JSON payload.") from exc
    if not isinstance(event, dict):
        raise WebhookVerificationError("Unexpected Clerk webhook payload.")
    return event


def clerk_user_email(data: dict[str, Any]) -> str | None:
    primary_id = data.get("primary_email_address_id")
    email_addresses = data.get("email_addresses") or []
    if not isinstance(email_addresses, list):
        return None

    primary_email = None
    first_email = None
    for email_address in email_addresses:
        if not isinstance(email_address, dict):
            continue
        email = email_address.get("email_address")
        if isinstance(email, str) and not first_email:
            first_email = email
        if email_address.get("id") == primary_id and isinstance(email, str):
            primary_email = email

    return primary_email or first_email


def clerk_user_display_name(data: dict[str, Any]) -> str | None:
    first_name = data.get("first_name")
    last_name = data.get("last_name")
    full_name = " ".join(
        part for part in [first_name, last_name] if isinstance(part, str) and part
    )
    return full_name or None


def clerk_user_avatar_url(data: dict[str, Any]) -> str | None:
    image_url = data.get("image_url") or data.get("profile_image_url")
    return image_url if isinstance(image_url, str) and image_url.strip() else None
