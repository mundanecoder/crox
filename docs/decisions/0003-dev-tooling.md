# 0003. Development Tooling

Date: 2026-08-27

## Status

Accepted

## Context

Crox now has a Next.js frontend and a FastAPI backend. The project needs a
small set of repeatable local commands that work for both parts of the
monorepo without requiring contributors to remember long command strings.

## Decision

Use:

- `pnpm` for frontend workspace dependencies and scripts.
- `uv` for backend Python dependency locking, virtualenv creation and command
  execution.
- `just` as the preferred local command runner.
- Nix as an optional dev shell for contributors who already use Nix.

The root `package.json` keeps CI-friendly scripts for common commands, while
the root `justfile` provides the human-facing command surface.

## Consequences

- Backend dependencies are locked in `backend/uv.lock`.
- Backend commands should run through `uv run`.
- The standard local verification command is `just check`.
- Nix is not required to work on Crox.
