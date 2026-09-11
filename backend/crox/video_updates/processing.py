from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Protocol
from urllib.parse import quote
from urllib.request import urlopen

from sqlalchemy.orm import Session

from crox.issues.models import IssueVideoUpdateStatus
from crox.issues.repository import IssueRepository
from crox.issues.service import (
    MAX_VIDEO_UPDATE_DURATION_SECONDS,
    MAX_VIDEO_UPDATE_PUBLISHED_SIZE_BYTES,
)
from crox.storage import StorageSigner


PROCESSED_VIDEO_CONTENT_TYPE = "video/mp4"
THUMBNAIL_CONTENT_TYPE = "image/jpeg"
PUBLISHED_VIDEO_WIDTH = 480
PUBLISHED_VIDEO_HEIGHT = 854
SAFETY_FRAME_INTERVAL_SECONDS = 5
SAFETY_FRAME_LIMIT = 6
SAFETY_FRAME_CONTENT_TYPE = "image/jpeg"


class VideoProcessingError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class VideoTranscodeResult:
    width: int
    height: int
    duration_seconds: int
    size_bytes: int


class VideoTranscoder(Protocol):
    def transcode_to_vertical_mp4(
        self,
        *,
        source_path: Path,
        output_path: Path,
        thumbnail_path: Path,
    ) -> VideoTranscodeResult:
        ...


class VideoFrameSampler(Protocol):
    def sample_frames(
        self,
        *,
        video_path: Path,
        output_dir: Path,
    ) -> list[Path]:
        ...


class VideoObjectStore(Protocol):
    def download_to_path(self, *, storage_key: str, destination_path: Path) -> None:
        ...

    def upload_from_path(
        self,
        *,
        storage_key: str,
        source_path: Path,
        content_type: str,
    ) -> None:
        ...


@dataclass(frozen=True, slots=True)
class SafetyDecision:
    status: IssueVideoUpdateStatus
    moderation_status: str
    reason: str | None = None


class SimpleVideoSafetyScanner:
    _review_terms = frozenset(
        {
            "harass",
            "harassment",
            "hate",
            "kill",
            "nude",
            "nudity",
            "porn",
            "sex",
            "threat",
            "violence",
        }
    )

    def scan_text(self, *, title: str, caption: str) -> SafetyDecision:
        text = f"{title} {caption}".lower()
        matched = sorted(term for term in self._review_terms if term in text)
        if matched:
            return SafetyDecision(
                status=IssueVideoUpdateStatus.REVIEW_REQUIRED,
                moderation_status="text_review_required",
                reason=(
                    "This clip needs moderator review because its title or caption "
                    "may contain unsafe language."
                ),
            )
        return SafetyDecision(
            status=IssueVideoUpdateStatus.PUBLISHED,
            moderation_status="passed_basic_text_check",
        )


class SignedUrlVideoObjectStore:
    def __init__(self, storage_signer: StorageSigner) -> None:
        self._storage_signer = storage_signer

    def download_to_path(self, *, storage_key: str, destination_path: Path) -> None:
        download_url = self._storage_signer.create_download_url(
            storage_key=storage_key,
            expires_in_seconds=900,
        )
        with urlopen(download_url, timeout=120) as response:
            destination_path.write_bytes(response.read())

    def upload_from_path(
        self,
        *,
        storage_key: str,
        source_path: Path,
        content_type: str,
    ) -> None:
        self._storage_signer.upload_object(
            storage_key=storage_key,
            content_type=content_type,
            body=source_path.read_bytes(),
        )


class SplitVideoObjectStore:
    def __init__(
        self,
        *,
        private_store: VideoObjectStore,
        public_store: VideoObjectStore,
    ) -> None:
        self._private_store = private_store
        self._public_store = public_store

    def download_to_path(self, *, storage_key: str, destination_path: Path) -> None:
        self._private_store.download_to_path(
            storage_key=storage_key,
            destination_path=destination_path,
        )

    def upload_from_path(
        self,
        *,
        storage_key: str,
        source_path: Path,
        content_type: str,
    ) -> None:
        self._public_store.upload_from_path(
            storage_key=storage_key,
            source_path=source_path,
            content_type=content_type,
        )


class FFmpegVideoTranscoder:
    _bitrate_attempts = ("900k", "700k", "500k")

    def transcode_to_vertical_mp4(
        self,
        *,
        source_path: Path,
        output_path: Path,
        thumbnail_path: Path,
    ) -> VideoTranscodeResult:
        self._ensure_tool("ffmpeg")
        self._ensure_tool("ffprobe")
        self._probe_source(source_path)

        last_size = 0
        for bitrate in self._bitrate_attempts:
            self._run_ffmpeg(source_path=source_path, output_path=output_path, bitrate=bitrate)
            last_size = output_path.stat().st_size
            if last_size <= MAX_VIDEO_UPDATE_PUBLISHED_SIZE_BYTES:
                break

        if last_size > MAX_VIDEO_UPDATE_PUBLISHED_SIZE_BYTES:
            raise VideoProcessingError(
                "Video could not be compressed under the 8 MB launch limit."
            )

        self._generate_thumbnail(output_path=output_path, thumbnail_path=thumbnail_path)
        duration_seconds = self._probe_duration_seconds(output_path)
        if duration_seconds > MAX_VIDEO_UPDATE_DURATION_SECONDS:
            raise VideoProcessingError("Video updates must be 60 seconds or shorter.")

        return VideoTranscodeResult(
            width=PUBLISHED_VIDEO_WIDTH,
            height=PUBLISHED_VIDEO_HEIGHT,
            duration_seconds=duration_seconds,
            size_bytes=last_size,
        )

    def _ensure_tool(self, tool_name: str) -> None:
        if shutil.which(tool_name) is None:
            raise VideoProcessingError(f"{tool_name} is not installed.")

    def _probe_source(self, source_path: Path) -> None:
        duration_seconds = self._probe_duration_seconds(source_path)
        if duration_seconds > MAX_VIDEO_UPDATE_DURATION_SECONDS:
            raise VideoProcessingError("Video updates must be 60 seconds or shorter.")

    def _probe_duration_seconds(self, path: Path) -> int:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        if result.returncode != 0:
            raise VideoProcessingError("Video metadata could not be read.")
        try:
            duration = float(json.loads(result.stdout)["format"]["duration"])
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise VideoProcessingError("Video metadata could not be read.") from exc
        return max(1, round(duration))

    def _run_ffmpeg(self, *, source_path: Path, output_path: Path, bitrate: str) -> None:
        filter_graph = (
            "[0:v]scale=480:854:force_original_aspect_ratio=increase,"
            "crop=480:854,boxblur=20:1[bg];"
            "[0:v]scale=480:854:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]"
        )
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(source_path),
                "-t",
                str(MAX_VIDEO_UPDATE_DURATION_SECONDS),
                "-filter_complex",
                filter_graph,
                "-map",
                "[v]",
                "-map",
                "0:a?",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-b:v",
                bitrate,
                "-maxrate",
                bitrate,
                "-bufsize",
                "1800k",
                "-c:a",
                "aac",
                "-b:a",
                "64k",
                "-movflags",
                "+faststart",
                str(output_path),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        if result.returncode != 0:
            raise VideoProcessingError("Video could not be processed.")

    def _generate_thumbnail(self, *, output_path: Path, thumbnail_path: Path) -> None:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                "00:00:01",
                "-i",
                str(output_path),
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(thumbnail_path),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        if result.returncode != 0:
            raise VideoProcessingError("Video thumbnail could not be generated.")


class FFmpegVideoFrameSampler:
    def sample_frames(
        self,
        *,
        video_path: Path,
        output_dir: Path,
    ) -> list[Path]:
        self._ensure_tool("ffmpeg")
        output_dir.mkdir(parents=True, exist_ok=True)
        output_pattern = output_dir / "frame-%03d.jpg"
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-vf",
                f"fps=1/{SAFETY_FRAME_INTERVAL_SECONDS},scale=320:-1",
                "-frames:v",
                str(SAFETY_FRAME_LIMIT),
                "-q:v",
                "3",
                str(output_pattern),
            ],
            capture_output=True,
            check=False,
            text=True,
        )
        if result.returncode != 0:
            raise VideoProcessingError("Video safety frames could not be generated.")

        frame_paths = sorted(output_dir.glob("frame-*.jpg"))
        if not frame_paths:
            raise VideoProcessingError("Video safety frames could not be generated.")
        return frame_paths

    def _ensure_tool(self, tool_name: str) -> None:
        if shutil.which(tool_name) is None:
            raise VideoProcessingError(f"{tool_name} is not installed.")


class VideoUpdateProcessingService:
    def __init__(
        self,
        db: Session,
        *,
        object_store: VideoObjectStore,
        transcoder: VideoTranscoder | None = None,
        frame_sampler: VideoFrameSampler | None = None,
        safety_scanner: SimpleVideoSafetyScanner | None = None,
        cdn_base_url: str | None = None,
    ) -> None:
        self._repository = IssueRepository(db)
        self._object_store = object_store
        self._transcoder = transcoder or FFmpegVideoTranscoder()
        self._frame_sampler = frame_sampler or FFmpegVideoFrameSampler()
        self._safety_scanner = safety_scanner or SimpleVideoSafetyScanner()
        self._cdn_base_url = cdn_base_url.strip().rstrip("/") if cdn_base_url else None

    def process_pending(self, *, limit: int = 5) -> int:
        processed = 0
        for video_update_id in self._repository.list_processing_video_update_ids(
            limit=limit
        ):
            if self.process_one(video_update_id=video_update_id):
                processed += 1
        return processed

    def process_one(self, *, video_update_id: str) -> bool:
        row = self._repository.get_video_update_with_issue(video_update_id)
        if row is None:
            return False
        video_update, issue, _creator = row
        if video_update.status != IssueVideoUpdateStatus.PROCESSING:
            return False

        safety_decision = self._safety_scanner.scan_text(
            title=video_update.title,
            caption=video_update.caption,
        )
        if safety_decision.status == IssueVideoUpdateStatus.REVIEW_REQUIRED:
            video_update.status = safety_decision.status
            video_update.moderation_status = safety_decision.moderation_status
            video_update.moderation_reason = safety_decision.reason
            self._repository.save_video_update(video_update)
            return True

        raw_object_key = video_update.raw_object_key or video_update.video_storage_key
        processed_key = f"processed-video-updates/{issue.id}/{video_update.id}/video-480p.mp4"
        thumbnail_key = f"processed-video-updates/{issue.id}/{video_update.id}/thumbnail.jpg"
        safety_frame_prefix = (
            f"processed-video-updates/{issue.id}/{video_update.id}/safety-frames"
        )
        safety_frame_object_keys: list[str] = []

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                source_path = tmp / "source"
                output_path = tmp / "video-480p.mp4"
                thumbnail_path = tmp / "thumbnail.jpg"
                safety_frame_dir = tmp / "safety-frames"
                self._object_store.download_to_path(
                    storage_key=raw_object_key,
                    destination_path=source_path,
                )
                result = self._transcoder.transcode_to_vertical_mp4(
                    source_path=source_path,
                    output_path=output_path,
                    thumbnail_path=thumbnail_path,
                )
                self._object_store.upload_from_path(
                    storage_key=processed_key,
                    source_path=output_path,
                    content_type=PROCESSED_VIDEO_CONTENT_TYPE,
                )
                self._object_store.upload_from_path(
                    storage_key=thumbnail_key,
                    source_path=thumbnail_path,
                    content_type=THUMBNAIL_CONTENT_TYPE,
                )
                safety_frame_dir.mkdir(parents=True, exist_ok=True)
                for index, frame_path in enumerate(
                    self._frame_sampler.sample_frames(
                        video_path=output_path,
                        output_dir=safety_frame_dir,
                    ),
                    start=1,
                ):
                    frame_key = f"{safety_frame_prefix}/frame-{index:03d}.jpg"
                    self._object_store.upload_from_path(
                        storage_key=frame_key,
                        source_path=frame_path,
                        content_type=SAFETY_FRAME_CONTENT_TYPE,
                    )
                    safety_frame_object_keys.append(frame_key)
        except (OSError, VideoProcessingError) as exc:
            video_update.status = IssueVideoUpdateStatus.PROCESSING_FAILED
            video_update.processing_error = str(exc)
            self._repository.save_video_update(video_update)
            return True

        video_update.video_storage_key = processed_key
        video_update.processed_object_key = processed_key
        video_update.thumbnail_object_key = thumbnail_key
        video_update.safety_frame_object_keys = safety_frame_object_keys
        video_update.cdn_url = self._cdn_url(processed_key)
        video_update.video_content_type = PROCESSED_VIDEO_CONTENT_TYPE
        video_update.video_width = result.width
        video_update.video_height = result.height
        video_update.duration_seconds = result.duration_seconds
        video_update.processed_size_bytes = result.size_bytes
        video_update.video_size_bytes = result.size_bytes
        video_update.moderation_status = "passed_basic_safety_check"
        video_update.moderation_reason = (
            "Basic text safety passed. "
            f"{len(safety_frame_object_keys)} sampled frames were stored for review."
        )
        video_update.status = IssueVideoUpdateStatus.PUBLISHED
        video_update.published_at = datetime.now(UTC)
        self._repository.save_video_update(video_update)
        return True

    def _cdn_url(self, storage_key: str) -> str | None:
        if not self._cdn_base_url:
            return None
        return f"{self._cdn_base_url}/{quote(storage_key, safe='/-_.~')}"
