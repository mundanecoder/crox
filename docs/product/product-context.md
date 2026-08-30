# Product Context

Crox is an issue-based civic action network.

## Core Workflow

```text
Visitor
  -> Google login
  -> Normal user
  -> issue request or role application
  -> review
  -> approved issue room or approved special role
```

## Issue Creation

Normal users submit issue requests.

Admins can create issue drafts, but two other moderators must approve with
proper recorded reasons before publication.

## Special Roles

Special roles are reviewed separately from normal account creation.

Public special identity roles include:

- Local verifier.
- Lawyer.
- Activist.
- Subject expert.
- Journalist/media contributor.

Platform permission roles include:

- Moderator.
- Admin.
- Super admin.

## Later Media Direction

Crox can later become a news and media platform on top of the civic issue
network.

The news/media area is the fourth pillar: public-interest information by the
people and for the people. It should combine issue-room evidence, verified
local updates and broader news context across district, state, India and world
levels.

The first media expansion should focus on verified public-interest updates from
approved issue rooms. Later, Crox can cover broader local, national and world
news through journalist/media contributors and editorial workflows.

Scraped headlines must be stored before display instead of rendered directly
from a live external feed. Each stored item should keep a stable schema with
source, canonical URL hash, requested geography, detected geography, category,
topics, civic relevance, classification summary, classification status and raw
source payload. Azure OpenAI may classify the item when configured, but fallback
classification must still write the same fields so downstream feeds, filters and
future editorial review do not depend on provider availability.

Scraping should run as small filter-scoped jobs rather than one broad scrape:
public schools, public health, citizen grievances, roads and transport, water
and flooding, sanitation and waste, public safety, government services, jobs and
livelihoods, and environment can be ingested separately for the selected
geography. This keeps provenance clear, reduces duplicate ambiguity and makes
future scheduled jobs retryable by filter.

Paid subscriptions can be added later for the media layer: premium explainers,
briefings, archives, newsletters and investigative reporting support. Paid
subscriptions must stay separate from civic participation credits and must not
give users more moderation power, evidence credibility or issue visibility.

The detailed partner payment and revenue model lives in
`docs/product/payment-and-revenue-model.md`.

Before payment or partner billing, Crox must pass the private UAT plan in
`docs/product/uat-before-payment.md`. That plan breaks the work into small
phases and requires reconciliation after each phase before moving forward.
