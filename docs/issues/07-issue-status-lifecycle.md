# P1: Add Issue Status Lifecycle And Progress Updates

## Goal

Issue rooms need a controlled lifecycle so progress can be tracked beyond creation.

## Scope

Add status transitions for published issues and moderator/admin progress updates.

## Backend

- Current MVP status values are open, resolved, and archived.
- Added staff-only issue listing for moderation so moderators/admins can see open, resolved, and archived issue rooms.
- Added staff-only issue visibility status update for open/archived transitions.
- Require moderator/admin permission for status changes.
- Require a reason for visibility changes.
- Audit status changes.

## Frontend

- Add status badge and progress timeline to issue detail.
- Added moderation-page controls for moderators/admins to hide public issue rooms by archiving them, or restore archived rooms to public visibility.
- Show status changes in activity feed if issue #06 is done.

## Tests

- Moderator can update issue status with reason.
- Normal user cannot update issue status.
- Moderator/admin can list archived issue rooms even when they are hidden from public issue routes.
- Invalid transitions are rejected if transition rules are defined.
- Status update is audited.

## Acceptance Criteria

- Issue progress can be updated after approval.
- Status changes are visible and accountable.

## Out Of Scope

- SLA calculations.
- Notifications.
