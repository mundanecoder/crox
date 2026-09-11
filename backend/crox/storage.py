from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import hmac
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

from crox.core.config import Settings


@dataclass(frozen=True)
class PresignedUpload:
    upload_url: str
    method: str
    headers: dict[str, str]
    expires_in_seconds: int


class StorageSigner(Protocol):
    def create_upload_url(
        self,
        *,
        storage_key: str,
        content_type: str,
        expires_in_seconds: int,
    ) -> PresignedUpload:
        ...

    def create_download_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        ...

    def upload_object(
        self,
        *,
        storage_key: str,
        content_type: str,
        body: bytes,
    ) -> None:
        ...


class StorageConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class S3StorageConfig:
    bucket_name: str
    endpoint_url: str
    access_key: str
    secret_key: str
    region: str | None = None


class S3StorageSigner:
    def __init__(self, config: S3StorageConfig) -> None:
        self._bucket_name = config.bucket_name.strip()
        self._endpoint_url = config.endpoint_url.strip().rstrip("/")
        self._access_key = config.access_key.strip()
        self._secret_key = config.secret_key.strip()
        parsed = urlparse(self._endpoint_url)
        host_parts = parsed.netloc.split(".")
        self._region = config.region or (
            host_parts[1]
            if len(host_parts) >= 4 and host_parts[0] == "s3"
            else "auto"
        )

    def create_upload_url(
        self,
        *,
        storage_key: str,
        content_type: str,
        expires_in_seconds: int,
    ) -> PresignedUpload:
        return PresignedUpload(
            upload_url=self._presign(
                method="PUT",
                storage_key=storage_key,
                expires_in_seconds=expires_in_seconds,
            ),
            method="PUT",
            headers={"Content-Type": content_type},
            expires_in_seconds=expires_in_seconds,
        )

    def create_download_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        return self._presign(
            method="GET",
            storage_key=storage_key,
            expires_in_seconds=expires_in_seconds,
        )

    def upload_object(
        self,
        *,
        storage_key: str,
        content_type: str,
        body: bytes,
    ) -> None:
        parsed = urlparse(self._object_url(storage_key))
        now = datetime.now(UTC)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = sha256(body).hexdigest()
        headers = {
            "host": parsed.netloc,
            "content-type": content_type,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }
        signed_headers = ";".join(sorted(headers))
        canonical_headers = "".join(
            f"{key}:{headers[key].strip()}\n" for key in sorted(headers)
        )
        credential_scope = f"{date_stamp}/{self._region}/s3/aws4_request"
        canonical_request = "\n".join(
            [
                "PUT",
                quote(parsed.path or "/", safe="/-_.~"),
                "",
                canonical_headers,
                signed_headers,
                payload_hash,
            ]
        )
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                sha256(canonical_request.encode()).hexdigest(),
            ]
        )
        signature = hmac.new(
            _signing_key(
                self._secret_key,
                date_stamp=date_stamp,
                region=self._region,
            ),
            string_to_sign.encode(),
            sha256,
        ).hexdigest()
        request_headers = {key: value for key, value in headers.items() if key != "host"}
        request_headers["Authorization"] = (
            "AWS4-HMAC-SHA256 "
            f"Credential={self._access_key}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, "
            f"Signature={signature}"
        )
        try:
            with urlopen(
                Request(
                    self._object_url(storage_key),
                    data=body,
                    headers=request_headers,
                    method="PUT",
                ),
                timeout=60,
            ) as response:
                if response.status not in {200, 201}:
                    raise StorageConfigurationError("Object storage upload failed.")
        except (HTTPError, URLError) as exc:
            raise StorageConfigurationError("Object storage upload failed.") from exc

    def _presign(
        self,
        *,
        method: str,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        now = datetime.now(UTC)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        credential_scope = f"{date_stamp}/{self._region}/s3/aws4_request"
        parsed = urlparse(self._endpoint_url)
        host = parsed.netloc
        path = f"/{self._bucket_name}/{storage_key}"
        encoded_path = quote(path, safe="/-_.~")
        signed_headers = "host"
        query_params = {
            "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
            "X-Amz-Credential": f"{self._access_key}/{credential_scope}",
            "X-Amz-Date": amz_date,
            "X-Amz-Expires": str(expires_in_seconds),
            "X-Amz-SignedHeaders": signed_headers,
        }
        canonical_query = urlencode(sorted(query_params.items()), quote_via=quote)
        canonical_request = "\n".join(
            [
                method,
                encoded_path,
                canonical_query,
                f"host:{host}\n",
                signed_headers,
                "UNSIGNED-PAYLOAD",
            ]
        )
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                sha256(canonical_request.encode()).hexdigest(),
            ]
        )
        signature = hmac.new(
            _signing_key(
                self._secret_key,
                date_stamp=date_stamp,
                region=self._region,
            ),
            string_to_sign.encode(),
            sha256,
        ).hexdigest()
        return (
            f"{self._endpoint_url}{encoded_path}"
            f"?{canonical_query}&X-Amz-Signature={signature}"
        )

    def _object_url(self, storage_key: str) -> str:
        return f"{self._endpoint_url}/{quote(self._bucket_name)}/{quote(storage_key, safe='/-_.~')}"


class B2S3StorageSigner(S3StorageSigner):
    def __init__(self, settings: Settings) -> None:
        config = _private_storage_config(settings)
        if config is None:
            raise StorageConfigurationError("Private object storage is not configured.")
        super().__init__(config)


def _signing_key(secret_key: str, *, date_stamp: str, region: str) -> bytes:
    date_key = hmac.new(
        f"AWS4{secret_key}".encode(), date_stamp.encode(), sha256
    ).digest()
    region_key = hmac.new(date_key, region.encode(), sha256).digest()
    service_key = hmac.new(region_key, b"s3", sha256).digest()
    return hmac.new(service_key, b"aws4_request", sha256).digest()


class DisabledStorageSigner:
    def create_upload_url(
        self,
        *,
        storage_key: str,
        content_type: str,
        expires_in_seconds: int,
    ) -> PresignedUpload:
        raise StorageConfigurationError("Object storage is not configured.")

    def create_download_url(
        self,
        *,
        storage_key: str,
        expires_in_seconds: int,
    ) -> str:
        raise StorageConfigurationError("Object storage is not configured.")

    def upload_object(
        self,
        *,
        storage_key: str,
        content_type: str,
        body: bytes,
    ) -> None:
        raise StorageConfigurationError("Object storage is not configured.")


def create_storage_signer(settings: Settings) -> StorageSigner:
    provider = settings.private_storage_provider or settings.storage_provider
    if provider == "local" and settings.storage_provider in {"b2", "s3"}:
        provider = settings.storage_provider
    if provider not in {"b2", "s3"}:
        return DisabledStorageSigner()
    try:
        config = _private_storage_config(settings)
        if config is None:
            return DisabledStorageSigner()
        return S3StorageSigner(config)
    except StorageConfigurationError:
        return DisabledStorageSigner()


def create_public_storage_signer(settings: Settings) -> StorageSigner | None:
    if not _has_public_storage_configuration(settings):
        return None
    if (settings.public_storage_provider or "s3") not in {"s3", "b2"}:
        raise StorageConfigurationError("CROX_PUBLIC_STORAGE_PROVIDER must be s3 or b2.")
    return S3StorageSigner(_public_storage_config(settings))


def public_storage_base_url(settings: Settings) -> str | None:
    value = settings.public_storage_base_url or settings.video_cdn_base_url
    if not value:
        return None
    return value.strip().rstrip("/")


def public_storage_url(settings: Settings, storage_key: str) -> str:
    base_url = public_storage_base_url(settings)
    if not base_url:
        raise StorageConfigurationError(
            "CROX_PUBLIC_STORAGE_BASE_URL or CROX_VIDEO_CDN_BASE_URL is not configured."
        )
    return f"{base_url}/{quote(storage_key, safe='/-_.~')}"


def _private_storage_config(settings: Settings) -> S3StorageConfig | None:
    bucket_name = settings.private_storage_bucket_name or settings.b2_bucket_name
    endpoint_url = settings.private_storage_endpoint_url or settings.b2_endpoint_url
    key_id = settings.private_storage_key_id or settings.b2_key_id
    application_key = (
        settings.private_storage_application_key or settings.b2_application_key
    )

    if not bucket_name:
        raise StorageConfigurationError("CROX_PRIVATE_STORAGE_BUCKET_NAME is not configured.")
    if not endpoint_url:
        raise StorageConfigurationError("CROX_PRIVATE_STORAGE_ENDPOINT_URL is not configured.")
    if not key_id:
        raise StorageConfigurationError("CROX_PRIVATE_STORAGE_KEY_ID is not configured.")
    if not application_key:
        raise StorageConfigurationError(
            "CROX_PRIVATE_STORAGE_APPLICATION_KEY is not configured."
        )
    return S3StorageConfig(
        bucket_name=bucket_name,
        endpoint_url=endpoint_url,
        access_key=key_id,
        secret_key=application_key,
        region=settings.private_storage_region,
    )


def _public_storage_config(settings: Settings) -> S3StorageConfig:
    missing = [
        name
        for name, value in {
            "CROX_PUBLIC_STORAGE_BUCKET_NAME": settings.public_storage_bucket_name,
            "CROX_PUBLIC_STORAGE_ENDPOINT_URL": settings.public_storage_endpoint_url,
            "CROX_PUBLIC_STORAGE_KEY_ID": settings.public_storage_key_id,
            "CROX_PUBLIC_STORAGE_APPLICATION_KEY": settings.public_storage_application_key,
        }.items()
        if not value
    ]
    if missing:
        raise StorageConfigurationError(
            f"Public object storage is missing: {', '.join(missing)}."
        )
    return S3StorageConfig(
        bucket_name=settings.public_storage_bucket_name or "",
        endpoint_url=settings.public_storage_endpoint_url or "",
        access_key=settings.public_storage_key_id or "",
        secret_key=settings.public_storage_application_key or "",
        region=settings.public_storage_region,
    )


def _has_public_storage_configuration(settings: Settings) -> bool:
    return any(
        [
            settings.public_storage_provider,
            settings.public_storage_bucket_name,
            settings.public_storage_endpoint_url,
            settings.public_storage_key_id,
            settings.public_storage_application_key,
        ]
    )
