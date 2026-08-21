# Crox

Crox is an issue-based civic action network for India.

This repository is currently in the planning and foundation stage. The purpose
of this README is to make the product direction clear for both humans and AI
agents before implementation starts.

## What We Are Building

People already use chat apps and social media to raise their voice, protest,
share proof, tag officials and ask for help. Crox turns that scattered
behavior into a structured civic platform.

Crox is not starting as a normal social network. The first product is an
issue-room platform:

```text
Issue request -> review -> approved issue room -> evidence -> help -> action -> progress
```

Later, after trust and moderation work, Crox can expand into broader social
networking.

Approved issue rooms can also have moderator/admin-created discussion streams
for structured debate, expert help, public hearings and action planning.

## Core Rules

- Users do not directly create public issue rooms.
- Users submit issue requests.
- Moderators accept, reject, merge or ask for more information.
- Admins can create issue drafts, but two other moderators must approve with
  recorded reasons before publication.
- Every public issue room must have a topic and honest geography scope.
- Every public post must belong to an approved issue room.
- Issue discussion streams must belong to an approved issue room.
- Discussion streams can be created by moderators, admins or super admins.
- Special roles require review; votes and referrals are signals, not automatic
  approvals.
- Users and special-role users have limited participation credits.
- New accounts cannot randomly comment on every issue or flood the platform.
- Participation limits increase through useful, verified and non-abusive
  behavior.
- Important decisions must be auditable.

## Core User Journey

```text
Visitor
  -> Google login
  -> Normal user
  -> Submit issue request or apply for role
  -> Review
  -> Approved issue room or approved special role
```

## Issue Geography

Issues can be:

- India-wide.
- State-wise.
- District-wise.
- City, town, village, ward or locality-wise.
- Exact location or affected-area based.

Use the narrowest honest geography scope.

## Roles

Platform permission roles:

- Moderator.
- Admin.
- Super admin.

Public special identity roles:

- Affected citizen.
- Local verifier.
- Lawyer.
- Activist.
- Subject expert.
- Journalist/media contributor.

Future public identity roles:

- NGO representative.
- Public official representative.
- Researcher/data contributor.

## Trust Credits

Crox should use trust credits as an internal participation and rate-limit
system.

Credits are not money. They control how much a user can interact with public
issues. This protects the platform from spam, bot-like behavior, harassment and
random low-quality commenting.

Credits may limit:

- Comments.
- Evidence uploads.
- Issue requests.
- Supports or votes.
- Reports.
- Help requests.
- Tags to lawyers, activists, experts or moderators.

Credits should increase when users:

- Add useful evidence.
- Comment constructively.
- Have issue requests accepted.
- Stay active without violations.
- Help progress an issue.
- Receive moderator helpful marks.
- Earn verified special roles.

Credits should decrease or become restricted when users:

- Spam many issue rooms.
- Post off-topic comments.
- Upload misleading evidence.
- Harass people.
- Receive valid reports.
- Repeat rejected issue requests.
- Abuse a special role.

Trust must come from useful civic behavior, moderation history, evidence quality
and issue relevance. It should not come from popularity alone.

## Issue Discussion Streams

Crox can support issue-related debate or discussion streams.

These streams are not random livestreams. They are structured spaces attached
to approved issue rooms.

Streams can be used for:

- Public debate.
- Lawyer guidance.
- Expert discussion.
- Activist planning.
- Local citizen hearing.
- Evidence review.
- Progress update.
- Authority or contractor response, when relevant and safe.

Streams can be created by:

- Moderators.
- Admins.
- Super admins.

Viewers may be allowed to:

- Watch.
- Ask questions.
- Vote on useful questions.
- Submit evidence.
- Request to speak.
- Join as approved speakers.

Participation must be controlled by trust credits, role permissions and
moderator tools. After a stream ends, useful outcomes should return to the
issue room as summaries, verified facts, disputed claims, action items and
follow-up responsibilities.

## What To Build First

Do not start with reels, generic social networking, complex feeds or
microservices.

Build this first:

1. Google login.
2. Normal user account.
3. Issue request submission.
4. AI/basic pre-check placeholder.
5. Duplicate-check placeholder.
6. Moderator issue request review.
7. Admin issue draft flow with two-moderator approval.
8. Approved issue room page.
9. Evidence records.
10. Comments/posts with moderation status.
11. Trust credit limits for comments, issue requests and evidence uploads.
12. Moderator/admin-created issue discussion stream model.
13. Role application and referral workflow.
14. Audit logs.

## Future Scope

Future features after the core trust system works:

- Full social feed.
- Direct messages.
- Stories/reels.
- AI-generated short/reel summaries for highly supported verified issues.
- Mobile app.
- Public organization pages.
- Advanced search and recommendations.

AI shorts/reels must be human-reviewed, privacy-checked and linked back to the
full issue room.

## Recommended Tech Stack

- Frontend: Next.js + TypeScript.
- Backend: FastAPI + Python.
- Database: PostgreSQL.
- Geo: PostGIS later.
- Cache/queue: Redis.
- Workers: Celery, Dramatiq or RQ.
- Storage: S3-compatible object storage.
- Search: PostgreSQL full-text first, OpenSearch later.
- Maps: MapLibre GL JS.
- Auth: Google OAuth first.

## Architecture Approach

Start as a modular monolith.

Do not start with many GitHub repositories or microservices. Keep frontend,
backend, workers, docs and infra in one repo until the domain boundaries are
stable.

Backend modules should follow:

```text
router -> policy -> service -> repository
```

Business logic should not live inside API route handlers.

## Repository Layout

```text
apps/web/                 Next.js frontend
backend/crox/          FastAPI backend modules
backend/tests/             Backend tests
workers/crox_worker/   Background jobs
packages/shared-types/     Shared generated/client types later
packages/ui/               Shared UI package later
docs/product/              Product docs
docs/architecture/         Technical architecture docs
docs/api/                  API docs
docs/runbooks/             Production runbooks
docs/decisions/            Architecture decision records
docs/moderation/           Moderation and safety docs
docs/security/             Security docs
infra/                     Docker, compose, Terraform, later Kubernetes
scripts/                   Developer automation
```

## Production Foundations

From the beginning, the project should include:

- Ruff for Python lint/format.
- Pyright for Python type checking.
- pytest for backend tests.
- TypeScript strict mode.
- frontend lint/typecheck/build.
- GitHub Actions.
- audit logs.
- structured logs.
- request IDs.
- Sentry later.
- Prometheus/Grafana later.
- database migrations.
- `.env.example`.
- clear contribution and security docs.

## Notes For AI Agents

When working in this repository:

- Do not convert this into a normal social app first.
- Do not let users directly create public issue rooms.
- Keep issue review, role review, content review and complaint review separate.
- Enforce trust credits so new or abusive users cannot flood issue rooms.
- Keep issue discussion streams attached to approved issue rooms.
- Keep platform permission roles separate from public special identity roles.
- Keep future AI shorts/reels under future scope.
- Prefer clear documentation and module boundaries before adding complexity.
- Do not introduce microservices unless explicitly requested.
