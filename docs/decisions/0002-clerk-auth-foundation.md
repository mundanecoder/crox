# 0002. Clerk Auth Foundation

Date: 2026-08-27

## Status

Accepted

## Context

Crox is a role-based civic platform. Clerk handles user identity, but Crox must
own platform permissions because moderation, admin actions, credits and audit
history are product-domain decisions.

The first backend slice needs to authenticate requests from the Next.js
frontend, resolve the authenticated Clerk user into an internal Crox user and
enforce platform roles before issue-request workflows are connected.

## Decision

Use Clerk for identity and the Crox backend database for platform roles.

The frontend sends a Clerk session token to the FastAPI backend with:

```text
Authorization: Bearer <token>
```

The backend verifies the token through a Clerk auth adapter, attaches a
`ClerkIdentity` to the request and lazily creates an internal Crox user with
the default `normal_user` role when the user first reaches a protected endpoint.

Role gates are backend dependencies:

```text
require_user
require_moderator
require_admin
```

## Consequences

- Frontend role state is only presentation state, never authorization.
- A delayed Clerk webhook cannot block a first authenticated request.
- Moderator/admin changes can be audited in Crox later.
- The same foundation can support issue requests, moderation queues and the
  future credit ledger.
