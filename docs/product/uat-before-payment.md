# UAT Before Payment

Payment should not be built before Crox proves the core civic trust loop with
10-20 private users. The payment layer depends on confidence that issue
submission, moderation, evidence, public feed, room activity and safety controls
work without developer intervention.

## UAT Principle

Move one phase at a time. At the end of every phase, reconcile whether the job
is actually done before starting the next phase.

Reconciliation questions:

- Did the feature work end to end in the app?
- Did the backend enforce the rule, not only the frontend?
- Did the UI show clear loading, success and failure states?
- Did approved content appear publicly only when it should?
- Did unapproved content stay hidden?
- Did the tests or manual checks cover the critical behavior?
- Is there any known bug that would confuse a private UAT user?

If any answer is no, keep the phase open.

## Current Execution Status

Current phase: Phase 4, Attachments and Storage.

Completed in this slice:

- Added repeatable `just storage-check` command.
- `just storage-check` verifies real B2 upload, signed download and byte match.
- `just storage-check` also verifies presigned browser upload CORS for the
  configured local frontend origin.
- The storage check now exits as failed if download bytes do not match or B2
  browser-upload CORS is not valid.
- Documented the storage check in `docs/runbooks/local-development.md`.

Reconciliation status:

- Local API health check: done.
- Local upload CORS preflight from `http://localhost:3000`: done for upload URL
  creation and backend upload fallback.
- Real B2 storage upload/download probe: done through `just storage-check`.
- Presigned B2 browser upload CORS preflight: done through `just storage-check`.
- Repeatable storage health command: done.
- Attachment/evidence visibility regression tests: done.
- Type/lint verification: done.
- Python compile check for the storage tool: done.
- Signed-in browser submission with the user's Clerk session: still needed as a
  final human-session UAT check.
- Existing attachment visibility tests cover that unapproved/pending evidence
  stays out of public issue surfaces.

Previous phases:

- Phase 1, Auth, Users and Profiles: implementation completed; live visual
  avatar verification remains a UAT check.
- Phase 2, Database and Migration Health: implementation completed; signed-in
  `/api/v1/users/me` and `/api/v1/issue-requests/mine` live checks still need a
  browser/session token.
- Phase 3, Issue Request Creation: upload progress, public preview,
  byline-choice, help-needed request selection and backend two-image approval
  safety are implemented. Final signed-in browser submission remains a UAT
  check because it requires the user's Clerk session.

Phase 2 completed so far:

- Verified Alembic current revision is `20260830_0022 (head)`.
- Verified Alembic has a single head: `20260830_0022`.
- Added local database health, recovery and delete-behavior guidance to
  `docs/runbooks/local-development.md`.
- Added regression coverage for Clerk deleted-user handling so referenced
  civic history is anonymized instead of physically deleted.
- Confirmed public `/api/v1/issues` and `/api/v1/news` return 200 after the
  latest migration.

Phase 2 reconciliation status:

- Clean migration test: done through `tests/test_alembic_config.py`.
- Current local database at head: done.
- Route-policy tests: done.
- FK-safe Clerk user deletion: done.
- Live signed-in checks for `/api/v1/users/me` and
  `/api/v1/issue-requests/mine`: still need a browser/session token to verify
  outside tests.

## Phase 1: Auth, Users and Profiles

Goal: users should be able to sign in, appear correctly and navigate profile
links without 500s or 404s.

Small tasks:

- Fix Clerk user resolution so duplicate email records do not crash requests.
- Make webhook user upsert idempotent by Clerk user ID and email.
- Confirm `/api/v1/users/me` works for an existing user.
- Confirm profile links such as `/profiles/:username` or `/profiles/:handle`
  resolve to an actual page.
- Use Clerk avatar and display name where available.
- Respect the user's choice to show their name or appear as "Crox user".
- Add backend tests for duplicate Clerk/email handling.
- Add a manual UAT check for sign out, sign in and returning user refresh.

Reconcile before moving on:

- A returning user can refresh any app page without auth/user 500s.
- Comment avatars and names link to working profile pages.
- Private display choice is visible consistently in feed, room and discussion.

## Phase 2: Database and Migration Health

Goal: a fresh or existing database should match the codebase schema.

Small tasks:

- Run Alembic from base to head on a clean database.
- Run Alembic head on the current local database.
- Confirm every model field has a migration.
- Confirm no runtime error references a missing column.
- Add/keep tests for Alembic config and route policy coverage.
- Write a short local reset/recovery runbook for development data.
- Check foreign-key delete behavior for users, issue requests, issues,
  attachments, comments and help offers.

Current notes:

- Alembic head is now `20260830_0022`.
- Local database has been upgraded to head.
- Clerk user deletion no longer physically deletes referenced user rows.

Reconcile before moving on:

- `GET /api/v1/issues`, `/api/v1/issue-requests/mine` and `/api/v1/users/me`
  return successfully after a clean server restart.
- No manual database edits are needed for normal local startup.
- Delete behavior is intentional and documented.

## Phase 3: Issue Request Creation

Goal: a normal user can submit a complete issue request with enough evidence
for review.

Small tasks:

- Keep the issue request form compact and step-based where needed.
- Require the minimum evidence policy before approval. For MVP, require at
  least two evidence images for issue approval.
- Allow optional video, audio, PDF, spreadsheet and document uploads.
- Show upload progress for each file.
- Show a full post preview before final submission.
- Let the user choose whether their name is public or shown as "Crox user".
- Let the user request help types: media, lawyer/legal, subject expert,
  NGO/volunteer and local verifier.
- Ensure custom category works when predefined topic does not fit.
- Confirm submit failure shows a useful error, not only `NetworkError`.

Reconcile before moving on:

- A private UAT user can submit a real issue without your help.
- The submitted request appears in the user's own request list.
- The request does not appear in public feed before moderation approval.

## Phase 4: Attachments and Storage

Goal: evidence files should upload, preview and stay private/public according
to moderation state.

Small tasks:

- Confirm Backblaze B2 or configured object storage works from backend env.
- Allow PUT/upload CORS from `http://localhost:3000` for local development.
- Store every attachment with storage key, file name, content type, size,
  uploader, review status and parent request/issue.
- Render image previews inside the app.
- Render video previews inside the app with native controls.
- Show non-media files as downloadable evidence cards.
- Add attachment carousel in request review, issue room and feed card.
- Prevent attachment approval from approving the whole issue.
- Publish attachments only when both the attachment and parent issue are
  approved for public display.
- Add conservative file size and type validation.

Reconcile before moving on:

- Images and videos upload with progress and display in-app.
- Private evidence is visible to owner/admin reviewer but not public users.
- Public feed shows approved evidence only after the main issue is approved.

## Phase 5: Moderation Queue

Goal: moderators can review requests efficiently and understand what needs a
decision.

Small tasks:

- Make the review queue readable on small laptop screens.
- Add a detail modal for full-width review without changing the main page
  layout.
- Show title, facts, place, map, topic, scope, creator display choice,
  duplicate status, help requested and attachments.
- Show attachment carousel and preview inside the modal.
- Show requested help types and let reviewer approve visible help types.
- Keep approve and reject controls compact and side by side.
- Require a rejection reason.
- Keep assigned reviewer visible.
- Keep duplicate and clear statuses understandable.
- Fix under-review counts so approved/rejected/deleted items no longer remain
  counted as under review.

Reconcile before moving on:

- A moderator can approve or reject one selected request without horizontal
  overflow or hidden critical data.
- Help-needed data is visible before approval.
- Approval creates or updates the public issue exactly once.

## Phase 6: Public Feed

Goal: approved issues should appear as useful social-style civic cards.

Small tasks:

- Show only approved public issues.
- Use a clean card hierarchy with fewer nested boxes.
- Keep Open room at the top only.
- Show primary image/video with carousel support.
- Show support, affected, evidence, discussion and challenge counts as a single
  coherent action row.
- Let users support and mark affected directly from feed.
- Let users add discussion comments directly from feed.
- Show latest discussion below the media/content.
- Show replies with collapse/expand behavior.
- Limit visible nesting to three reply levels.
- Remove duplicated Open room buttons.
- Add filter for whether the feed shows issues, news or both.
- Preserve good loading skeletons and empty states.

Reconcile before moving on:

- A private user can understand an issue card in under 10 seconds.
- Feed actions update counts and comments without page confusion.
- No unapproved issue, edit or attachment leaks into the feed.

## Phase 7: Issue Room

Goal: every approved issue opens into a complete public room.

Small tasks:

- Fix approved issue routes so `/issues/:slug` never 404s for published issues.
- Show issue summary, status, location, map, evidence, discussion, help needed,
  progress and accountable parties.
- Use responsive left/right layout where it helps, but avoid awkward empty
  columns.
- Add compact icon actions for watch, affected, evidence and discussion.
- Show evidence carousel with verified/unverified labels.
- Add discussion thread with comments and replies.
- Add evidence submission from room, routed back to moderation.
- Show skeleton that matches the final layout during loading.
- Add delete/edit controls for owner/admin with clear visibility rules.

Reconcile before moving on:

- Opening any feed issue leads to a usable room.
- Room evidence, comments and help requests match the feed card.
- New room evidence is pending until reviewed.

## Phase 8: Comments, Replies and Safety

Goal: discussion should be immediate, understandable and accountable.

Small tasks:

- Comments publish immediately by default.
- Add reply and reply-to-reply up to three levels.
- Add collapse/expand for reply trails.
- Store a one-time Article 19(2) comment acknowledgement on the user account
  before allowing comments or replies.
- Add report comment action.
- Add like/upvote or useful action if needed.
- Add basic edit marker for edited comments.
- Add delete/hide behavior for own comment and moderator action.
- Add rate limit or credit limit for comment abuse.
- Add backend tests for nesting depth and authorization.

Reconcile before moving on:

- A user can add a comment and see it in feed and room.
- Reply nesting never exceeds three levels.
- Moderator can hide abusive discussion without deleting the issue.

## Phase 9: Help Needed and Special Role Placeholder

Goal: help requests should exist in the UI now, while full onboarding can come
later.

Small tasks:

- Show approved help needs on issue cards and rooms.
- Add raise-hand actions for media, lawyer/legal, subject expert,
  NGO/volunteer and local verifier.
- For MVP, keep raise-hand as a submitted expression of interest.
- Do not route users to a broken onboarding page.
- Store offer text, credentials/context note, role requested and issue ID.
- Keep help offers private until reviewed.
- Let admin view help offers for an issue.
- Add future role verification questions to the product docs.

Reconcile before moving on:

- A normal user can click a help action and submit interest.
- The public issue does not claim the helper is verified until reviewed.
- Admin can see who raised their hand and for what role.

## Phase 10: News MVP

Goal: news should support the civic feed without breaking the core issue
product.

Small tasks:

- Store scraped news in the database before display.
- Keep source, canonical URL, source URL, image URL, summary, detailed summary,
  category, geography and classifier fields.
- Remove raw Google RSS HTML and URL fragments from summaries.
- Use image when available and fallback visual when not.
- Support India, state, district and world filters.
- Support topic chips with scroll arrows and no horizontal overflow.
- Let user choose whether news appears in feed.
- Let user choose state, district and topics for news in feed.
- Keep scraper jobs filter-scoped and repeatable.
- Avoid showing provider/internal classifier status to users.

Reconcile before moving on:

- News page has usable data for the selected filter or a clear empty state.
- Feed news preferences persist after refresh.
- News cards open in-app detail view with summary and source.

## Phase 11: Admin Safety and Audit

Goal: admin and moderator actions should be enforceable and reviewable.

Small tasks:

- Classify every route as public, authenticated, owner, moderator or admin.
- Enforce access in backend dependencies/services.
- Add audit rows for approve, reject, delete, hide, restore and assignment.
- Add reason fields for destructive or visibility-changing actions.
- Keep owner delete separate from admin delete.
- Make sure frontend hides controls but backend remains source of truth.
- Add tests for route access policies.

Reconcile before moving on:

- A normal user cannot call moderator/admin routes directly.
- Every approval/rejection/delete has actor, time and reason where needed.
- A bad request can be traced after UAT.

## Phase 12: UAT Run

Goal: validate with 10-20 private users before payment or partner billing.

Small tasks:

- Prepare 5-10 realistic seed/test issues across different topics.
- Invite 10-20 users with clear private UAT expectations.
- Ask each user to submit one issue or interact with two existing issues.
- Ask moderators to review real submissions.
- Track every bug as auth, upload, moderation, feed, room, comments, news,
  mobile, performance or copy.
- Record whether the user needed help to complete the task.
- Fix P0/P1 blockers before inviting more users.
- Create a short UAT report with what worked, what broke and what remains.

Reconcile before moving on:

- No normal UAT flow creates a 500.
- Users can complete submission, approval, feed interaction and room discussion
  without developer support.
- Moderators understand the queue and can make decisions.
- Payment and partner onboarding can start only after this stage is green.

## What Counts as Done

The UAT-before-payment work is done only when:

- The main civic loop works end to end.
- Backend permissions protect every sensitive action.
- Storage and attachments behave correctly.
- Moderation gates public visibility.
- Feed and room reflect the same approved state.
- Comments work with safe limits.
- News is optional and does not confuse the issue feed.
- Admins can recover from bad content.
- A private user can use the app without developer explanation.
