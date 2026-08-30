# Local Development Runbook

The first frontend application is scaffolded in `apps/web`.

## Current Frontend Stack

- Next.js App Router.
- TypeScript.
- Tailwind CSS.
- shadcn-style component structure.
- lucide-react icons.
- class-variance-authority for component variants.
- clsx and tailwind-merge for class composition.

TanStack Query should be added later when the frontend starts calling FastAPI
for issue feeds, issue rooms, auth state or moderation queues. It is not needed
for the first static landing page.

## Commands

```bash
pnpm dev:web
pnpm dev:api
pnpm test:api
pnpm lint
pnpm build
pnpm typecheck
```

The web app runs at:

```text
http://localhost:3000
```

## Backend Commands

The backend lives in `backend` and starts as a FastAPI modular monolith. Use
`uv` for Python dependency management.

```bash
cd backend
uv sync --extra dev
uv run uvicorn crox.main:app --reload --host 127.0.0.1 --port 8000
```

Run the backend tests from the repository root:

```bash
pnpm test:api
```

Run database migrations:

```bash
just db-check
just db-current
just db-init
```

Use `just db-stamp-head` only when an existing database already has the current
schema but does not yet have an Alembic revision recorded.

Check object storage upload and signed download configuration:

```bash
just storage-check
```

The storage check uploads a tiny diagnostic text object and downloads it back
through the same storage signer used by issue evidence uploads. It also checks
that the presigned upload URL accepts browser `PUT` preflight from the configured
local frontend origin. It prints only non-secret status fields.

## Database Health and Recovery

The local backend should run from Alembic migrations, not manual database edits.
When the API starts returning errors such as `UndefinedColumn`, first check
whether the database is behind the codebase.

Check the current local database revision:

```bash
cd backend
uv run alembic current
```

Check the codebase migration head:

```bash
cd backend
uv run alembic heads
```

Bring the local database to the current schema:

```bash
cd backend
uv run alembic upgrade head
```

The expected local state for the current UAT track is:

```text
20260830_0022 (head)
```

Use a clean migration check when adding new tables or columns:

```bash
cd backend
uv run --extra dev pytest tests/test_alembic_config.py
```

This test upgrades a fresh temporary SQLite database to `head` and confirms the
core tables and columns exist. It does not replace a real PostgreSQL migration
check, but it catches missing migration files and stale Alembic head values.

If the local database has the right schema but no Alembic revision row, use
`just db-stamp-head`. Do not stamp a database that is missing columns. Stamping
only records the revision; it does not create missing schema.

If the local database is badly broken during development, prefer one of these
paths:

- Create a new local database and run `uv run alembic upgrade head`.
- Restore from a known-good backup and then run `uv run alembic upgrade head`.
- For disposable test data only, drop/recreate through your PostgreSQL tool and
  rerun migrations.

Do not manually delete rows from `users` to fix Clerk test accounts. Civic data
references users through issue requests, issues, comments, attachments, help
offers, watches and affected markers. Clerk `user.deleted` webhooks anonymize
the internal user row instead of physically deleting it so civic history and
foreign keys stay valid.

Current delete behavior:

- Clerk user deletion: anonymizes the `users` row.
- Issue request deletion: allowed through the issue request service for owners
  or admins according to request status; related request attachments are
  removed by the repository path before the request is deleted.
- Public issue deletion: should not be done with raw SQL. Use the product
  deletion/admin flow when available so evidence, comments, help applications,
  watches, affected markers and audit history remain consistent.
- Comment/evidence support removal: use the service methods so counters are
  decremented correctly.
- Watch/affected removal: use the service methods so issue counters are
  decremented correctly.

If a foreign-key error appears during manual cleanup, stop and inspect the
referencing table named in the error. Do not force-delete parent rows. Either
use the relevant service method or anonymize the parent identity when the
historical civic record must remain.

For local frontend-to-backend calls, set:

```bash
NEXT_PUBLIC_CROX_API_URL=http://127.0.0.1:8000
CROX_CORS_ORIGINS=http://localhost:3000
CLERK_AUTHORIZED_PARTIES=http://localhost:3000
CROX_BOOTSTRAP_ADMIN_EMAILS=founder@example.com
```

## Just Commands

`just` is the preferred local command runner when available:

```bash
just setup
just web
just api
just test-api
just db-check
just db-init
just db-current
just db-stamp-head
just storage-check
just check
```

## Optional Nix Shell

The repo includes an optional `flake.nix` for developers who use Nix:

```bash
nix develop
just setup
```

Nix is optional. The normal path is still `pnpm`, `uv` and `just`.

## Future Local Services

- PostgreSQL.
- Redis.
- Worker process.
