# P0: Add Evidence Attachments For Issue Requests

## Goal

Users should attach supporting evidence to issue requests, not only write an evidence note.

## Scope

Add backend data model and frontend UI for evidence attachment metadata. Actual upload storage can be local/mock for the first slice if object storage is not ready.

## Backend

- Add `issue_request_attachments` table.
- Fields: id, issue_request_id, uploader_user_id, attachment_type, file_name, content_type, size_bytes, storage_key or external_url, created_at.
- Create Alembic migration.
- Add endpoint to list attachments for a request.
- Add endpoint to create attachment metadata.
- Enforce creator/moderator access.

## Frontend

- Replace disabled attachment controls with working metadata capture.
- Allow image/video/document/link categories.
- Show attached evidence in request form and tracker.
- Show attachments in moderation detail/review panel.

## Tests

- Creator can add attachment metadata to own submitted request.
- Other normal user cannot add to someone else's request.
- Moderator can view attachments.
- Validation rejects unsupported attachment types.

## Acceptance Criteria

- Issue requests can store multiple evidence attachments.
- Moderators can see evidence attachments during review.
- Access checks are enforced server-side.

## Out Of Scope

- Final production object storage integration.
- Virus scanning.

