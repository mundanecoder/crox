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
