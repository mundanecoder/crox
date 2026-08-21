# Repository Strategy

## Recommendation

Use one monorepo-style repository first.

Do not split Crox into many GitHub repositories at the beginning.

## Why One Repo First

- Faster development.
- Easier CI.
- Easier refactoring.
- Easier contributor onboarding.
- Shared product docs stay close to code.
- Backend, frontend and workers evolve together.

## When To Split Later

Split only when there is real pressure:

- A service needs independent deployment.
- A package has many external consumers.
- CI becomes too slow even after optimization.
- Teams need separate ownership.
- Security boundaries require separation.

Possible future repos:

- `crox` main app.
- `crox-mobile`.
- `crox-infra`.
- `crox-public-data`.
- `crox-sdk`.

For now, keep one repository.

