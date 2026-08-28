# P0: Add Issue Request Detail View

## Goal

Moderators need a full detail surface for one request instead of relying only on table rows.

## Scope

Create an issue request detail view or drawer that shows all request facts, duplicate context, evidence notes, map location, and review actions.

## Backend

- Add `GET /api/v1/issue-requests/{id}` for authorized viewers.
- Normal users may view their own request.
- Moderators/admins may view submitted requests in the review workflow.
- Return same base fields as `IssueRequestResponse`.

## Frontend

- Add detail route or drawer from `/moderation`.
- Show title, description, topic, scope, location, coordinates, evidence note, duplicate status, created time, and review status.
- Keep approve/reject actions in the detail view.
- Link from `/requests` tracker to the detail view for the current user's own request.

## Tests

- Creator can fetch own request.
- Moderator can fetch queue request.
- Other normal user cannot fetch someone else's request.
- Detail page typecheck/lint passes.

## Acceptance Criteria

- Reviewer can inspect one request fully before deciding.
- Request owner can track their own request details.
- Unauthorized users cannot inspect other users' requests.

## Out Of Scope

- File uploads.
- Comments.

