# Crox Frontend Contract

## UI Skill Choice

For substantive frontend UI work, use this order:

1. `ui-ux` as the product and UX quality gate.
2. `frontend-production-shadcn` for production React, TypeScript and Tailwind execution.
3. Existing local UI skills such as `frontend-design`, `harden`, `polish`, `adapt`, or `critique` when the task specifically needs them.

## Product UI Rules

- Crox app surfaces are civic workflow tools, not marketing pages.
- Prioritize the user task, current state, next action and recovery path.
- Keep role, permission and request-state decisions visible only where they help the user act.
- Use Iconify icons for new frontend UI surfaces.
- Use backend data as the source of truth for user roles and issue-request status.
- Frontend authorization is a UX layer only. Backend authorization remains the security boundary.

## Required Frontend Check

Before broad frontend changes, write a short UI gate:

```txt
Project stage:
Surface type:
Primary user task:
First decision:
Information priority:
Recovery path:
Mobile primary action:
Permissions/state risks:
Verification plan:
```
