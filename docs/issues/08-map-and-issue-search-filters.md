# P1: Add Map And Issue Search Filters

## Goal

Users should find public issue rooms by topic, status, location, and text search.

## Scope

Add filters to `/map` and public issue list endpoints.

## Backend

- Add query params to `GET /api/v1/issues`: search, topic, status, scope.
- Keep route protected.
- Add pagination if the endpoint can grow large.

## Frontend

- Add search and filter controls on `/map`.
- Filter map markers and issue list consistently.
- Keep map centered and usable on mobile.
- Add clear empty state when no issue matches.

## Tests

- Backend filter tests for search/topic/status/scope.
- Frontend typecheck/lint/build pass.

## Acceptance Criteria

- Users can narrow public issue rooms without scanning every marker.
- Map and list show the same filtered result set.

## Out Of Scope

- Geospatial radius search.
- Advanced ranking.

