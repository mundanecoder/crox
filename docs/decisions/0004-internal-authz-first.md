# 0004. Internal Authz First

Date: 2026-08-27

## Status

Accepted

## Context

Crox needs role and permission enforcement before issue request intake becomes
real. Mature external systems such as OPA, Casbin, OpenFGA and SpiceDB are good
references, but adding them during P1 would add operational complexity before
the Crox permission vocabulary has stabilized.

## Decision

Build a small internal authorization module first.

The module exposes:

- `ActorContext`: the authenticated Crox actor used for authorization.
- `AuthzFeature` and `AuthzAction`: the controlled permission vocabulary.
- Pure policy checks in `checker.py`.
- FastAPI dependencies in `dependencies.py`.

Authorization remains backend-only. Frontend role state is never trusted.

## Consequences

- Every protected route must declare an auth policy.
- Route classification tests fail when a new route is not categorized.
- Platform role changes go through an admin-only backend endpoint.
- Role changes create audit events.
- External engines can be evaluated later when the permission model earns that
  complexity.
