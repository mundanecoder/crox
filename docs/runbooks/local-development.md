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
pnpm lint
pnpm build
pnpm typecheck
```

The web app runs at:

```text
http://localhost:3000
```

## Future Local Services

- FastAPI backend.
- PostgreSQL.
- Redis.
- Worker process.
