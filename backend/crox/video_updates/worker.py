import argparse
import time

from crox.core.config import get_settings
from crox.core.database import create_engine_and_sessionmaker
from crox.storage import create_storage_signer, create_video_processed_storage_signer
from crox.video_updates.processing import (
    SignedUrlVideoObjectStore,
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
    storage_signer = create_storage_signer(settings)
    object_store = SignedUrlVideoObjectStore(storage_signer)
    processed_object_store = SignedUrlVideoObjectStore(
        create_video_processed_storage_signer(settings)
    )

    while True:
        with session_factory() as db:
            processed_count = VideoUpdateProcessingService(
                db,
                object_store=object_store,
                processed_object_store=processed_object_store,
                cdn_base_url=settings.video_cdn_base_url,
            ).process_pending(limit=args.limit)
            db.commit()

        print(f"processed_video_updates={processed_count}", flush=True)
        if not args.loop:
            break
        time.sleep(max(1, args.sleep_seconds))


if __name__ == "__main__":
    main()
