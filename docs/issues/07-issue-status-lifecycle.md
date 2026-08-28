# P1: Add Issue Status Lifecycle And Progress Updates

## Goal

Issue rooms need a controlled lifecycle so progress can be tracked beyond creation.

## Scope

Add status transitions for published issues and moderator/admin progress updates.

## Backend

- Define allowed issue statuses: open, verifying, action_planned, resolved, archived.
- Add endpoint to update issue status.
- Require moderator/admin permission for status changes.
- Require a reason or progress note for status changes.
- Audit status changes.

## Frontend

- Add status badge and progress timeline to issue detail.
- Add moderator/admin status change control.
- Show status changes in activity feed if issue #06 is done.

## Tests

- Moderator can update issue status with reason.
- Normal user cannot update issue status.
- Invalid transitions are rejected if transition rules are defined.
- Status update is audited.

## Acceptance Criteria

- Issue progress can be updated after approval.
- Status changes are visible and accountable.

## Out Of Scope

- SLA calculations.
- Notifications.

