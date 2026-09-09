import unittest

from crox.core.config import Settings
from crox.storage import create_video_processed_storage_signer


class StorageSignerTest(unittest.TestCase):
    def test_video_processed_signer_uses_processed_bucket_when_cdn_enabled(self) -> None:
        signer = create_video_processed_storage_signer(
            Settings(
                storage_provider="b2",
                b2_bucket_name="private-raw",
                b2_processed_bucket_name="public-processed",
                b2_endpoint_url="https://s3.us-east-005.backblazeb2.com",
                b2_key_id="test-key-id",
                b2_application_key="test-application-key",
                video_cdn_base_url="https://cdn.crox.test/file/public-processed",
            )
        )

        upload = signer.create_upload_url(
            storage_key="processed-video-updates/issue/video.mp4",
            content_type="video/mp4",
            expires_in_seconds=900,
        )

        self.assertIn(
            "s3.us-east-005.backblazeb2.com/public-processed/processed-video-updates",
            upload.upload_url,
        )

    def test_video_processed_signer_uses_private_bucket_without_cdn(self) -> None:
        signer = create_video_processed_storage_signer(
            Settings(
                storage_provider="b2",
                b2_bucket_name="private-raw",
                b2_processed_bucket_name="public-processed",
                b2_endpoint_url="https://s3.us-east-005.backblazeb2.com",
                b2_key_id="test-key-id",
                b2_application_key="test-application-key",
                video_cdn_base_url=None,
            )
        )

        upload = signer.create_upload_url(
            storage_key="processed-video-updates/issue/video.mp4",
            content_type="video/mp4",
            expires_in_seconds=900,
        )

        self.assertIn(
            "s3.us-east-005.backblazeb2.com/private-raw/processed-video-updates",
            upload.upload_url,
        )


if __name__ == "__main__":
    unittest.main()
