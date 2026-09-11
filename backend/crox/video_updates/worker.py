import argparse
import time

from crox.core.config import get_settings
from crox.core.database import create_engine_and_sessionmaker
from crox.storage import (
    StorageConfigurationError,
    create_public_storage_signer,
    create_storage_signer,
    public_storage_base_url,
)
from crox.video_updates.processing import (
    SignedUrlVideoObjectStore,
    SplitVideoObjectStore,
    VideoUpdateProcessingService,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Process pending Crox video updates.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--sleep-seconds", type=int, default=15)
    args = parser.parse_args()

    settings = get_settings()
    _engine, session_factory = create_engine_and_sessionmaker(settings.database_url)
    private_store = SignedUrlVideoObjectStore(create_storage_signer(settings))
    public_storage_signer = create_public_storage_signer(settings)
    cdn_base_url = public_storage_base_url(settings)
    if public_storage_signer is not None and not cdn_base_url:
        raise StorageConfigurationError(
            "CROX_PUBLIC_STORAGE_BASE_URL or CROX_VIDEO_CDN_BASE_URL is required "
            "when public storage is configured."
        )
    object_store = (
        SplitVideoObjectStore(
            private_store=private_store,
            public_store=SignedUrlVideoObjectStore(public_storage_signer),
        )
        if public_storage_signer is not None
        else private_store
    )

    while True:
        with session_factory() as db:
            processed_count = VideoUpdateProcessingService(
                db,
                object_store=object_store,
                cdn_base_url=cdn_base_url,
            ).process_pending(limit=args.limit)
            db.commit()

        print(f"processed_video_updates={processed_count}", flush=True)
        if not args.loop:
            break
        time.sleep(max(1, args.sleep_seconds))


if __name__ == "__main__":
    main()
