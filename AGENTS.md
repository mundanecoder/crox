## Agent skills

### Issue tracker

Issues and specs for this repo live in GitHub Issues. See `docs/agents/issue-tracker.md`.

### Triage labels

This repo uses the default Matt Pocock skill triage labels. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses single-context domain docs. See `docs/agents/domain.md`.

### Working discipline

Use the Matt Pocock skills workflow for non-trivial work:

- Align first with grilling or grill-with-docs style questions before ambiguous product work.
- Use codebase-design before reshaping backend modules, seams or policy boundaries.
- Use tdd for implementation slices: test public behavior, make it pass, then refactor.
- Use to-tickets style breakdowns for multi-step work.
- Use code-review style checks before calling a slice complete.

Crox production rule: backend behavior must be tested, database changes must use
Alembic, route access must be explicitly classified, and frontend app screens
must not rely on client-only checks for security.

### Frontend UI discipline

For substantive frontend UI changes, use `ui-ux` first as the product/UX quality
gate, then `frontend-production-shadcn` for production React, TypeScript and
Tailwind execution. Follow `docs/frontend/FRONTEND_CONTRACT.md`.
