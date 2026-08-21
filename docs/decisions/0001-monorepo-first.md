# 0001: Monorepo First

## Decision

Crox should start as one monorepo-style repository.

## Reason

The product boundaries are still evolving. One repo keeps frontend, backend,
workers, docs and infrastructure easy to refactor together.

## Consequences

- CI must be organized by path.
- Module boundaries must be enforced by code structure.
- Future splits remain possible.

