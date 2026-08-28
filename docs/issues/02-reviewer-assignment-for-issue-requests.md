# P0: Add Reviewer Assignment For Issue Requests

## Goal

Moderators and admins should assign submitted issue requests to a reviewer so queue ownership is clear.

## Scope

Add reviewer assignment to issue requests and expose it in the moderation queue.

## Backend

- Add nullable `assigned_reviewer_user_id` to `issue_requests`.
- Create Alembic migration.
- Add admin/moderator endpoint to assign or unassign a reviewer.
- Add filter `assigned_to=me/unassigned/all` or equivalent.
- Add audit log event when assignment changes.
- Prevent normal users from assigning reviewers.

## Frontend

- Add assigned reviewer column in `/moderation`.
- Add assignment control in the selected request panel.
- Add filter for unassigned/my assigned/all.
- Show loading and error states for assignment changes.

## Tests

- Migration includes assignment column.
- Moderator can assign an issue request.
- Normal user cannot assign.
- Assignment filter returns expected queue items.
- Audit event is written.

## Acceptance Criteria

- A moderator can assign a submitted request to a reviewer.
- The queue can show unassigned and assigned requests.
- Assignment changes are audited.

## Out Of Scope

- Notifications.
- Workload balancing algorithm.

