import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from crox.core.database import create_all_for_tests
from crox.issues.models import Issue, IssueStatus, IssueVideoUpdate, IssueVideoUpdateStatus
from crox.users.models import User
from crox.video_updates.processing import (
    SplitVideoObjectStore,
    VideoProcessingError,
    VideoTranscodeResult,
    VideoUpdateProcessingService,
)


class FakeObjectStore:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def download_to_path(self, *, storage_key: str, destination_path: Path) -> None:
        destination_path.write_bytes(self.objects[storage_key])

    def upload_from_path(
        self,
        *,
        storage_key: str,
        source_path: Path,
        content_type: str,
    ) -> None:
        del content_type
        self.objects[storage_key] = source_path.read_bytes()


class FakeTranscoder:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail

    def transcode_to_vertical_mp4(
        self,
        *,
        source_path: Path,
        output_path: Path,
        thumbnail_path: Path,
    ) -> VideoTranscodeResult:
        source_path.read_bytes()
        if self.fail:
            raise VideoProcessingError("Video could not be processed.")
        output_path.write_bytes(b"processed-video")
        thumbnail_path.write_bytes(b"thumbnail")
        return VideoTranscodeResult(
            width=480,
            height=854,
            duration_seconds=37,
            size_bytes=len(b"processed-video"),
        )


class FakeFrameSampler:
    def sample_frames(
        self,
        *,
        video_path: Path,
        output_dir: Path,
    ) -> list[Path]:
        video_path.read_bytes()
        frame_paths = [
            output_dir / "frame-001.jpg",
            output_dir / "frame-002.jpg",
            output_dir / "frame-003.jpg",
        ]
        for index, frame_path in enumerate(frame_paths, start=1):
            frame_path.write_bytes(f"frame-{index}".encode())
        return frame_paths


class VideoUpdateProcessingTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(self._tmpdir.name) / "video-processing.db"
        self.engine = create_engine(f"sqlite:///{db_path}")
        create_all_for_tests(self.engine)
        self.db = Session(self.engine)
        self.object_store = FakeObjectStore()
        self.user = User(
            clerk_user_id="user_processor",
            email="processor@example.com",
            display_name="Processor",
        )
        self.db.add(self.user)
        self.db.flush()
        self.issue = Issue(
            creator_user_id=self.user.id,
            slug="processing-issue",
            title="Processing issue",
            description="Issue with processing clips.",
            topic="roads",
            scope="District",
            location="Guwahati, Assam",
            evidence_note="",
            status=IssueStatus.OPEN,
        )
        self.db.add(self.issue)
        self.db.flush()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()
        self._tmpdir.cleanup()

    def test_processing_safe_clip_publishes_processed_video_and_thumbnail(self) -> None:
        video_update = self._add_processing_video_update(
            title="Drain overflow update",
            caption="Water level has reduced.",
        )
        service = VideoUpdateProcessingService(
            self.db,
            object_store=self.object_store,
            transcoder=FakeTranscoder(),
            frame_sampler=FakeFrameSampler(),
            cdn_base_url="https://cdn.crox.test/media/",
        )

        processed = service.process_one(video_update_id=video_update.id)

        self.assertTrue(processed)
        self.assertEqual(video_update.status, IssueVideoUpdateStatus.PUBLISHED)
        self.assertEqual(video_update.video_width, 480)
        self.assertEqual(video_update.video_height, 854)
        self.assertEqual(video_update.duration_seconds, 37)
        self.assertEqual(video_update.processed_size_bytes, len(b"processed-video"))
        self.assertEqual(video_update.video_size_bytes, len(b"processed-video"))
        self.assertEqual(video_update.moderation_status, "passed_basic_safety_check")
        self.assertEqual(
            video_update.moderation_reason,
            "Basic text safety passed. 3 sampled frames were stored for review.",
        )
        self.assertIsNotNone(video_update.published_at)
        self.assertIsNotNone(video_update.processed_object_key)
        self.assertIsNotNone(video_update.thumbnail_object_key)
        self.assertEqual(len(video_update.safety_frame_object_keys), 3)
        assert video_update.processed_object_key is not None
        assert video_update.thumbnail_object_key is not None
        for index, frame_key in enumerate(video_update.safety_frame_object_keys, start=1):
            self.assertEqual(
                self.object_store.objects[frame_key],
                f"frame-{index}".encode(),
            )
        self.assertEqual(
            video_update.cdn_url,
            f"https://cdn.crox.test/media/{video_update.processed_object_key}",
        )
        self.assertEqual(
            self.object_store.objects[video_update.processed_object_key],
            b"processed-video",
        )
        self.assertEqual(
            self.object_store.objects[video_update.thumbnail_object_key],
            b"thumbnail",
        )

    def test_processing_uses_private_source_and_public_outputs(self) -> None:
        public_store = FakeObjectStore()
        split_store = SplitVideoObjectStore(
            private_store=self.object_store,
            public_store=public_store,
        )
        video_update = self._add_processing_video_update(
            title="Drain overflow update",
            caption="Water level has reduced.",
        )
        service = VideoUpdateProcessingService(
            self.db,
            object_store=split_store,
            transcoder=FakeTranscoder(),
            frame_sampler=FakeFrameSampler(),
            cdn_base_url="https://cdn.crox.test",
        )

        processed = service.process_one(video_update_id=video_update.id)

        self.assertTrue(processed)
        assert video_update.processed_object_key is not None
        assert video_update.thumbnail_object_key is not None
        self.assertNotIn(video_update.processed_object_key, self.object_store.objects)
        self.assertNotIn(video_update.thumbnail_object_key, self.object_store.objects)
        self.assertEqual(
            public_store.objects[video_update.processed_object_key],
            b"processed-video",
        )
        self.assertEqual(
            public_store.objects[video_update.thumbnail_object_key],
            b"thumbnail",
        )
        for index, frame_key in enumerate(video_update.safety_frame_object_keys, start=1):
            self.assertEqual(public_store.objects[frame_key], f"frame-{index}".encode())
        self.assertEqual(
            video_update.cdn_url,
            f"https://cdn.crox.test/{video_update.processed_object_key}",
        )

    def test_processing_unsafe_text_goes_to_review_without_transcoding(self) -> None:
        video_update = self._add_processing_video_update(
            title="Threat at worksite",
            caption="This may include harassment.",
        )
        service = VideoUpdateProcessingService(
            self.db,
            object_store=self.object_store,
            transcoder=FakeTranscoder(),
        )

        processed = service.process_one(video_update_id=video_update.id)

        self.assertTrue(processed)
        self.assertEqual(video_update.status, IssueVideoUpdateStatus.REVIEW_REQUIRED)
        self.assertEqual(video_update.moderation_status, "text_review_required")
        self.assertIsNotNone(video_update.moderation_reason)
        self.assertIsNone(video_update.processed_object_key)

    def test_processing_error_marks_clip_failed_with_reason(self) -> None:
        video_update = self._add_processing_video_update(
            title="Drain overflow update",
            caption="Water level has reduced.",
        )
        service = VideoUpdateProcessingService(
            self.db,
            object_store=self.object_store,
            transcoder=FakeTranscoder(fail=True),
        )

        processed = service.process_one(video_update_id=video_update.id)

        self.assertTrue(processed)
        self.assertEqual(video_update.status, IssueVideoUpdateStatus.PROCESSING_FAILED)
        self.assertEqual(video_update.processing_error, "Video could not be processed.")
        self.assertIsNone(video_update.processed_object_key)

    def _add_processing_video_update(self, *, title: str, caption: str) -> IssueVideoUpdate:
        raw_object_key = f"issue-video-updates/{self.issue.id}/source.mp4"
        self.object_store.objects[raw_object_key] = b"raw-video"
        video_update = IssueVideoUpdate(
            issue_id=self.issue.id,
            creator_user_id=self.user.id,
            title=title,
            caption=caption,
            video_storage_key=raw_object_key,
            raw_object_key=raw_object_key,
            video_file_name="source.mp4",
            video_content_type="video/mp4",
            video_size_bytes=len(b"raw-video"),
            source_size_bytes=len(b"raw-video"),
            video_width=1280,
            video_height=720,
            duration_seconds=30,
            status=IssueVideoUpdateStatus.PROCESSING,
        )
        self.db.add(video_update)
        self.db.flush()
        return video_update


if __name__ == "__main__":
    unittest.main()
