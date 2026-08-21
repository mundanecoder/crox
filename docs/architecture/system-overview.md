# System Overview

## Architecture

Crox should start as a modular monolith.

```text
Next.js frontend
FastAPI backend
PostgreSQL database
Redis cache/queue
Worker process
S3-compatible object storage
```

## Backend Modules

- `auth`
- `users`
- `roles`
- `issue_requests`
- `admin_issue_drafts`
- `issues`
- `moderation`
- `evidence`
- `comments`
- `votes`
- `complaints`
- `notifications`
- `audit_logs`
- `geo`
- `media`
- `search`
- `ai`
- `core`

## Design Rule

```text
router -> policy -> service -> repository
```

Important decisions must create audit log entries.

