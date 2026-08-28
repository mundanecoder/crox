# P1: Add Public Issue Room Activity Feed

## Goal

Approved issue rooms should show a real activity timeline instead of only static seed data.

## Scope

Add activity entries tied to published issues.

## Backend

- Add `issue_activity_entries` table.
- Fields: id, issue_id, actor_user_id, entry_type, body, metadata_json, created_at.
- Create entry when issue request is approved.
- Add endpoint to list activity entries for an issue.
- Add endpoint for authorized users to add evidence/update entries.

## Frontend

- Issue detail page loads activity from backend.
- Show approval event, evidence updates, and moderator updates.
- Add empty/loading/error states.

## Tests

- Approval creates first activity entry.
- Issue activity list returns entries in correct order.
- Unauthorized requests are rejected.

## Acceptance Criteria

- Newly approved issue rooms have a real backend activity feed.
- Users can see the first approval event.

## Out Of Scope

- Reactions.
- Nested comments.
- Notifications.

