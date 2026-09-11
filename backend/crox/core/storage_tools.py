import json
from uuid import uuid4
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from crox.core.config import get_settings
from crox.storage import (
    StorageConfigurationError,
    create_public_storage_signer,
    create_storage_signer,
    public_storage_url,
)


def check() -> None:
    settings = get_settings()
    storage_key = f"diagnostics/upload-probe-{uuid4()}.txt"
    body = b"crox upload probe"

    try:
        signer = create_storage_signer(settings)
        signer.upload_object(
            storage_key=storage_key,
            content_type="text/plain",
            body=body,
        )
        download_url = signer.create_download_url(
            storage_key=storage_key,
            expires_in_seconds=60,
        )
        with urlopen(download_url, timeout=30) as response:
            downloaded = response.read()
            status_code = response.status
        cors_result = _check_upload_cors(
            signer=signer,
            storage_key=f"diagnostics/cors-probe-{uuid4()}.txt",
            origin=settings.cors_origins[0] if settings.cors_origins else None,
        )
        if downloaded != body:
            raise SystemExit("storage_check=failed reason=download_mismatch")
        if cors_result["upload_cors_checked"] and not cors_result["upload_cors_ok"]:
            raise SystemExit(
                "storage_check=failed reason=upload_cors_preflight_failed"
            )
        public_result = _check_public_storage(settings)
    except StorageConfigurationError as exc:
        raise SystemExit(f"storage_check=failed reason={exc}") from exc
    except OSError as exc:
        raise SystemExit("storage_check=failed reason=network_or_storage_error") from exc

    print(
        json.dumps(
            {
                "storage_check": "ok",
                "provider": settings.storage_provider,
                "download_status": status_code,
                "bytes": len(downloaded),
                "matches": downloaded == body,
                **cors_result,
                **public_result,
            },
            sort_keys=True,
        )
    )


def _check_public_storage(settings) -> dict[str, object]:
    signer = create_public_storage_signer(settings)
    if signer is None:
        return {
            "public_storage_checked": False,
            "public_storage_ok": False,
        }

    storage_key = f"diagnostics/public-probe-{uuid4()}.txt"
    body = b"crox public storage probe"
    signer.upload_object(
        storage_key=storage_key,
        content_type="text/plain",
        body=body,
    )
    with urlopen(public_storage_url(settings, storage_key), timeout=30) as response:
        downloaded = response.read()
        status_code = response.status
    if downloaded != body:
        raise SystemExit("storage_check=failed reason=public_download_mismatch")
    return {
        "public_storage_checked": True,
        "public_storage_ok": True,
        "public_download_status": status_code,
        "public_bytes": len(downloaded),
    }


def _check_upload_cors(
    *,
    signer,
    storage_key: str,
    origin: str | None,
) -> dict[str, object]:
    if not origin:
        return {
            "upload_cors_checked": False,
            "upload_cors_ok": False,
        }

    upload = signer.create_upload_url(
        storage_key=storage_key,
        content_type="text/plain",
        expires_in_seconds=60,
    )
    headers: dict[str, str] = {}
    status_code: int | None = None
    try:
        with urlopen(
            Request(
                upload.upload_url,
                method="OPTIONS",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "PUT",
                    "Access-Control-Request-Headers": "content-type",
                },
            ),
            timeout=30,
        ) as response:
            status_code = response.status
            headers = {
                key.lower(): value
                for key, value in dict(response.headers).items()
                if key.lower().startswith("access-control")
            }
    except HTTPError as exc:
        status_code = exc.code
        headers = {
            key.lower(): value
            for key, value in dict(exc.headers).items()
            if key.lower().startswith("access-control")
        }

    return {
        "upload_cors_checked": True,
        "upload_cors_ok": (
            status_code is not None
            and 200 <= status_code < 300
            and headers.get("access-control-allow-origin") in {origin, "*"}
            and "PUT" in headers.get("access-control-allow-methods", "")
            and "content-type" in headers.get("access-control-allow-headers", "").lower()
        ),
        "upload_cors_status": status_code,
    }


if __name__ == "__main__":
    check()
