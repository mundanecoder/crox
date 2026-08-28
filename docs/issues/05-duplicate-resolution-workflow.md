# P1: Add Duplicate Resolution Workflow

## Goal

When the Bloom duplicate pre-screen marks a request as a possible duplicate, moderators need a clear way to compare and resolve it.

## Scope

Add duplicate review actions for issue requests.

## Backend

- Add duplicate resolution fields if needed: `duplicate_resolution`, `duplicate_of_issue_request_id`, `duplicate_resolved_at`.
- Add endpoint to mark request as not duplicate.
- Add endpoint to reject as duplicate with a required reason.
- Add endpoint to link to an existing approved issue room when relevant.
- Audit duplicate resolution actions.

## Frontend

- In moderation detail panel, show possible duplicate request id.
- Add actions: not duplicate, reject as duplicate, link to existing issue.
- Require reason for duplicate rejection.
- Show duplicate resolution in `/requests` tracker.

## Tests

- Moderator can mark possible duplicate as clear.
- Moderator can reject as duplicate only with reason.
- Normal user cannot resolve duplicates.
- Audit log is created.

## Acceptance Criteria

- Possible duplicates do not stay ambiguous.
- Moderators can record why a duplicate decision was made.

## Out Of Scope

- Better duplicate matching algorithm.
- Full side-by-side compare UI.

