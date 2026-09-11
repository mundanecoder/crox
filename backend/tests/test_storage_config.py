import unittest

from crox.core.config import Settings
from crox.storage import (
    DisabledStorageSigner,
    S3StorageSigner,
    StorageConfigurationError,
    create_public_storage_signer,
    create_storage_signer,
    public_storage_url,
)


class StorageConfigTest(unittest.TestCase):
    def test_legacy_b2_settings_still_create_private_signer(self) -> None:
        settings = Settings(
            storage_provider="b2",
            b2_bucket_name="private-bucket",
            b2_endpoint_url="https://s3.us-east-005.backblazeb2.com",
            b2_key_id="key-id",
            b2_application_key="secret-key",
        )

        signer = create_storage_signer(settings)

        self.assertIsInstance(signer, S3StorageSigner)

    def test_public_storage_signer_is_optional(self) -> None:
        settings = Settings(
            public_storage_provider=None,
            public_storage_bucket_name=None,
            public_storage_endpoint_url=None,
            public_storage_key_id=None,
            public_storage_application_key=None,
        )

        signer = create_public_storage_signer(settings)

        self.assertIsNone(signer)

    def test_public_storage_requires_complete_configuration(self) -> None:
        settings = Settings(
            public_storage_provider="s3",
            public_storage_bucket_name="public-bucket",
            public_storage_endpoint_url=None,
            public_storage_key_id=None,
            public_storage_application_key=None,
        )

        with self.assertRaises(StorageConfigurationError):
            create_public_storage_signer(settings)

    def test_public_storage_url_uses_public_base_url(self) -> None:
        settings = Settings(
            public_storage_base_url="https://cdn.croxz.in/",
        )

        self.assertEqual(
            public_storage_url(settings, "processed/video file.mp4"),
            "https://cdn.croxz.in/processed/video%20file.mp4",
        )

    def test_local_private_storage_remains_disabled(self) -> None:
        settings = Settings(
            storage_provider="local",
            private_storage_provider="local",
            private_storage_bucket_name=None,
            private_storage_endpoint_url=None,
            private_storage_key_id=None,
            private_storage_application_key=None,
            b2_bucket_name=None,
            b2_endpoint_url=None,
            b2_key_id=None,
            b2_application_key=None,
        )

        signer = create_storage_signer(settings)

        self.assertIsInstance(signer, DisabledStorageSigner)


if __name__ == "__main__":
    unittest.main()
