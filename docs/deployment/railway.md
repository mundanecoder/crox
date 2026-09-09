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
6. Add the same database and B2 environment variables to the worker.
7. Set the worker start command.
8. Deploy worker and confirm logs show `processed_video_updates=0` when idle.
9. Upload a test clip.
10. Confirm the clip moves from `PROCESSING` to `PUBLISHED`, `REVIEW_REQUIRED`,
    or `PROCESSING_FAILED`.

## Video CDN

Keep raw uploads private. For CDN playback, create a separate public processed-media
bucket and configure the worker to write processed videos, thumbnails and safety
frames there:

```bash
CROX_B2_BUCKET_NAME=624785
CROX_B2_PROCESSED_BUCKET_NAME=YOUR_PUBLIC_PROCESSED_BUCKET
CROX_VIDEO_CDN_BASE_URL=https://cdn.croxz.in/file/YOUR_PUBLIC_PROCESSED_BUCKET
```

If `CROX_B2_PROCESSED_BUCKET_NAME` is not set, processed media stays in
`CROX_B2_BUCKET_NAME`. In that case, only use `CROX_VIDEO_CDN_BASE_URL` when that
bucket is publicly readable through the CDN; otherwise browsers receive a
Backblaze error response instead of `video/mp4`.

## Current Limitation

Cloudflare CDN publishing is the next stage. Until CDN URLs are configured, the
processed video can still be served through signed B2 download URLs for testing.
