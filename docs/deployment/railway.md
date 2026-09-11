# Railway Deployment

Use two Railway services from the same repository root directory: `backend`.

## Services

### API service

Root directory:

```text
backend
```

Dockerfile:

```text
backend/Dockerfile
```

Start command:

```bash
alembic upgrade head && uvicorn crox.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

The API service owns database migrations. Do not run migrations from the worker
service unless doing a manual repair.

### Video worker service

Root directory:

```text
backend
```

Dockerfile:

```text
backend/Dockerfile
```

Start command:

```bash
python -m crox.video_updates.worker --loop --sleep-seconds ${CROX_VIDEO_WORKER_SLEEP_SECONDS:-15} --limit ${CROX_VIDEO_WORKER_BATCH_LIMIT:-5}
```

The worker processes `PROCESSING` clips:

```text
download raw B2 video
-> ffprobe / ffmpeg
-> vertical 480p MP4
-> <= 8 MB published file
-> thumbnail
-> basic safety gate
-> PUBLISHED / REVIEW_REQUIRED / PROCESSING_FAILED
```

## Required Environment Variables

Set these on both API and worker services unless noted.

```bash
CROX_DATABASE_URL=
CROX_STORAGE_PROVIDER=b2
CROX_B2_BUCKET_NAME=
CROX_B2_ENDPOINT_URL=
CROX_B2_KEY_ID=
CROX_B2_APPLICATION_KEY=
```

Optional public processed-video storage:

```bash
CROX_PUBLIC_STORAGE_PROVIDER=s3
CROX_PUBLIC_STORAGE_BUCKET_NAME=
CROX_PUBLIC_STORAGE_ENDPOINT_URL=
CROX_PUBLIC_STORAGE_KEY_ID=
CROX_PUBLIC_STORAGE_APPLICATION_KEY=
CROX_PUBLIC_STORAGE_REGION=auto
CROX_PUBLIC_STORAGE_BASE_URL=https://cdn.croxz.in
```

When these public storage variables are present, the worker keeps raw user
uploads in the private B2 bucket and writes processed public videos, thumbnails,
and safety frames to the public bucket. `CROX_PUBLIC_STORAGE_BASE_URL` controls
the public playback URL stored on published clips. If it is omitted, the worker
falls back to `CROX_VIDEO_CDN_BASE_URL`.

Set these on the API service:

```bash
CLERK_SECRET_KEY=
CLERK_WEBHOOK_SECRET=
CROX_CORS_ORIGINS=https://your-frontend-domain
CROX_BOOTSTRAP_ADMIN_EMAILS=
```

Set these on the worker service:

```bash
CROX_VIDEO_WORKER_SLEEP_SECONDS=15
CROX_VIDEO_WORKER_BATCH_LIMIT=5
```

## Frontend Service

For the Next.js app, create a separate Railway service only if not using
Cloudflare Pages.

Root directory:

```text
apps/web
```

Build command:

```bash
pnpm install --frozen-lockfile && pnpm build
```

Start command:

```bash
pnpm start -- -p ${PORT:-3000}
```

Required frontend environment variables:

```bash
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=
CLERK_SECRET_KEY=
NEXT_PUBLIC_CROX_API_BASE_URL=https://your-api-domain
```

## Deploy Order

1. Create Postgres on Railway or attach the chosen external Postgres.
2. Create the API service from `backend`.
3. Add API environment variables.
4. Deploy API and confirm `/health`.
5. Create the video worker service from `backend`.
6. Add the same database, private B2, and optional public storage environment
   variables to the worker.
7. Set the worker start command.
8. Deploy worker and confirm logs show `processed_video_updates=0` when idle.
9. Upload a test clip.
10. Confirm the clip moves from `PROCESSING` to `PUBLISHED`, `REVIEW_REQUIRED`,
    or `PROCESSING_FAILED`.

## Processed Video Delivery

If public storage is configured, processed clips are uploaded to the public
bucket and exposed through `CROX_PUBLIC_STORAGE_BASE_URL`. If public storage is
not configured, processed clips continue to use the private storage signer and
signed download URLs for testing.
