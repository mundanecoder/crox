# Contributing

Crox is evidence-first and moderation-first.

## Contribution Standard

- Keep changes small and reviewable.
- Add tests for meaningful behavior.
- Do not add public claims without evidence.
- Keep product rules documented.
- Preserve auditability for moderation, roles and issue decisions.

## Local Quality Gates

Planned baseline:

- Ruff for Python lint/format.
- Pyright for Python type checking.
- pytest for backend tests.
- TypeScript strict mode.
- Frontend lint and build.
- Playwright smoke tests later.

## Module Rule

Backend routes should stay thin:

```text
router -> policies -> service -> repository
```

Business logic belongs in services, not route handlers.

