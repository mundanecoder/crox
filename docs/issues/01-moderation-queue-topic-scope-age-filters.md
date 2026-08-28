# P0: Add Topic, Scope, Age Filters To Moderation Queue

## Goal

Moderators should be able to narrow the issue request queue without scanning every submitted request.

## Scope

Add filters to the existing `/moderation` queue and backend review queue endpoint.

## Backend

- Add `topic` query param to `GET /api/v1/issue-requests/review-queue`.
- Add `scope` query param.
- Add `created_after` or `age` filter for recent/older requests.
- Keep existing `search`, `duplicate_check_status`, `limit`, and `offset`.
- Apply all filters together in the repository query.

## Frontend

- Add topic filter select.
- Add scope filter select.
- Add age filter select, for example all, today, 7 days, 30 days.
- Reset pagination to page 1 when a filter changes.
- Keep the selected request panel working after filter changes.

## Tests

- Backend test for topic filter.
- Backend test for scope filter.
- Backend test for age filter.
- Existing pagination/search tests must still pass.
- Frontend typecheck and lint must pass.

## Acceptance Criteria

- Moderator can filter submitted requests by topic, scope, and age.
- Filters combine correctly.
- Pagination metadata stays correct.
- Normal users still cannot access the queue.

## Out Of Scope

- Reviewer assignment.
- Audit log UI.
- Changing issue approval rules.

