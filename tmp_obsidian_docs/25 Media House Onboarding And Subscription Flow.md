# Media House Onboarding And Subscription Flow

## Product Idea

Crox should support a dedicated media-house workflow in addition to normal public
rooms.

The civic room layer remains open for citizens, affected people, moderators and
public discussion. The media-house layer gives journalists, independent
reporters, local media teams and digital publishers a newsroom-style workspace
to publish news, clips, field updates and source-backed coverage.

This should not be treated as a single "media person" badge. It should be an
organization-level product with its own onboarding, approval, subscription,
team roles, publishing rules and analytics.

## Core Rationale

Media houses need a different product surface from normal users.

Normal citizens mostly need to raise, follow and discuss public rooms. Media
teams need to plan coverage, upload content, manage drafts, assign people,
publish under a brand name and understand reach. Mixing both flows into one
profile would make the product confusing and would create unsafe permission
shortcuts.

The correct model is:

- Crox rooms are public civic spaces.
- Media houses cover rooms and publish public-interest content.
- Moderators govern safety, abuse, visibility and room quality.
- Admins manage platform-level trust, billing and access.

Payment should unlock professional workflow and business value. Payment should
not buy truth, moderation power or public credibility.

Verification should remain separate from subscription:

- A paid media house can still be unverified.
- A verified media house can still be on a limited/free plan.
- Direct publishing should require both verification and the right subscription
  or trust tier.
- Suspended media houses should lose publishing ability even if payment is
  active.

This protects Crox from becoming a paid amplification system while still
creating a clear revenue model.

## Main Objects

### Media Organization

The workspace that represents a media house, local publication, digital news
page, independent reporter, student media group or civic reporting team.

Recommended organization types:

- Local media house
- Digital news publication
- Independent reporter
- Student media group
- Civic media collective
- NGO media desk
- Other public-interest publisher

### Media Member

A Crox user who belongs to a media organization.

A user can be a normal Crox user at the platform level and still be an owner,
editor or reporter inside a media organization.

### Media Content

Content created from the media dashboard.

Recommended content types:

- News article
- Short clip
- Field update
- Image story
- Source explainer
- Document/evidence explainer
- Live coverage later

### Media Analytics

Aggregated metrics shown to the media organization.

Analytics must be organization-scoped and should not expose unsafe personal
viewer identity.

## Authorization Layers

### Platform Role

Controls what a user can do in Crox generally.

Examples:

- Normal user
- Moderator
- Super moderator
- Admin
- Super admin

### Media Organization Role

Controls what a user can do inside one media organization.

Recommended roles:

- Owner
- Admin
- Editor
- Reporter
- Contributor
- Viewer

These roles should not grant platform moderation permissions.

Example:

```text
Dipankar can be:
Normal user on Crox
Owner inside "Assam Civic Journal"
```

Another example:

```text
A moderator can also be:
Super moderator on Crox
Reporter inside a media organization
```

The two permission systems must stay separate.

## Media Organization Lifecycle

### 1. Draft

The user has started creating a media organization but has not submitted it.

Allowed:

- Edit organization name
- Add logo/banner
- Add basic profile
- Add website/social links
- Select coverage area
- Choose media type
- Save progress

Not allowed:

- Public publishing
- Verified badge
- Full team management
- Public organization promotion

### 2. Free Active

The organization exists on the free plan with limited capability.

Allowed:

- One media organization per owner
- One owner/admin
- Up to two additional users
- Create drafts
- Upload limited sample content
- Submit verification request
- Basic organization profile
- Minimal analytics
- Link draft coverage to rooms before review

Not allowed:

- Direct publish to News
- Verified badge unless separately approved
- Large video uploads
- Full analytics
- More than three total members
- Advanced editorial workflow
- Priority processing

### 3. Submitted For Review

The organization has sent its legitimacy/trust application to Crox admins.

Admin checks:

- Organization name
- Ownership/contact details
- Website or social presence
- Coverage area
- Content samples
- Whether it is independent or institutional
- Abuse/spam risk
- Whether the name impersonates another organization
- Whether the public profile is misleading

User state:

- They can continue preparing drafts.
- They can update missing information.
- They cannot claim public verification until approved.

### 4. Verified

Crox has approved the media organization as legitimate enough to receive a
public trust signal.

Allowed:

- Show verified media organization badge
- Show public media profile
- Publish with stronger trust labeling if subscription allows
- Attach coverage to public rooms with media identity

Important:

Verification is not a guarantee that every story is true. It means Crox has
reviewed the identity and legitimacy of the organization.

### 5. Subscribed

The organization has an active paid plan.

Allowed depending on plan:

- Direct news publishing if verified
- More team members
- More uploads
- More clips
- Full analytics
- Editor/reporter workflow
- Priority processing
- Better organization profile
- Room coverage dashboard

### 6. Restricted Or Suspended

Crox admin restricts or suspends the media organization due to abuse, payment
failure, identity risk, repeated misinformation, legal risk or policy breach.

Effects:

- Publishing disabled
- Public badge hidden or marked restricted
- Existing content may remain, be hidden or be review-gated
- Team actions may be frozen
- Owner sees reason and appeal path

## Free Plan Rules

The free version should exist to reduce friction and let real local media teams
understand the product before paying.

Suggested free limits:

- One media organization per owner
- One owner/admin
- Two additional users maximum
- Draft creation allowed
- Limited sample uploads
- Limited monthly media posts, or review-only posts
- Minimal analytics only
- No direct publishing until verified and allowed
- No advanced team roles beyond owner, reporter and viewer
- No priority review
- No custom public branding beyond logo, name and short description

Recommended free analytics:

- Total content views
- Total clips uploaded
- Total posts created
- Top three posts by views
- Basic room clicks generated
- Basic follower count

Do not include in free analytics:

- Detailed audience geography
- Full watch-time breakdown
- Source-link click analytics
- Exportable reports
- Team performance analytics
- Historical trend dashboards

## Paid Plan Unlocks

Paid plans should unlock workflow depth, scale and analytics.

Suggested paid capabilities:

- Direct News publishing for verified organizations
- More team seats
- Editor approval workflow
- Reporter assignments
- Content calendar later
- Higher upload limits
- Longer clips
- Full analytics
- Room coverage dashboard
- Public media profile page
- Advanced source/evidence management
- Priority moderation/review queue
- Organization archive

Payment buys professional tools. It should not buy:

- Moderator power
- Ability to hide citizen content
- Ability to suppress criticism
- Guaranteed verification
- Guaranteed front-page placement
- Ability to bypass safety review for high-risk claims

## Verification And Subscription Matrix

```text
Free + Unverified
- Can create org profile
- Can draft content
- Can upload limited samples
- Cannot directly publish
- No verified badge

Free + Verified
- Can show verified identity
- Can publish only within free limits or review-gated rules
- Minimal analytics
- Limited team

Paid + Unverified
- Can use paid workspace tools
- Cannot show verified badge
- Publishing may require review

Paid + Verified
- Full media-house experience
- Direct News publishing if member has permission
- Full analytics based on plan
- Team workflow enabled

Suspended
- Publishing blocked regardless of payment
- Admin review required for restoration
```

## Onboarding Flow

### Entry Points

Media onboarding can start from:

- Main onboarding after signup
- Profile/settings
- News page empty state
- Media dashboard route
- Pricing page
- Admin invite later

Recommended copy:

```text
Create a media house
Publish public-interest coverage, clips and field updates from a newsroom
workspace built around Crox rooms.
```

Primary options:

- Continue as citizen
- Create media house
- Join existing media house

### Step 1: Choose Media Path

Ask:

```text
How are you joining Crox?
```

Options:

- I represent a media house
- I am an independent reporter
- I am joining an existing media team

Rationale:

This avoids forcing every user into organization creation. It also supports solo
reporters without creating a separate product model.

### Step 2: Organization Basics

Fields:

- Organization name
- Organization type
- Short description
- Website
- Public email
- Phone/contact optional
- Logo
- Banner optional

User behavior:

- User should be able to save as draft.
- User should see what will be public.
- User should understand that misleading identity can cause rejection.

### Step 3: Coverage And Beats

Fields:

- Country
- State
- Districts
- Topics/beats
- Language

Examples of beats:

- Local governance
- Roads and infrastructure
- Environment
- Education
- Health
- Public funds
- Courts/legal
- Civic services
- Culture/community

Rationale:

Coverage scope helps Crox recommend rooms, prevent irrelevant publishing and
support analytics by geography/topic.

### Step 4: Ownership And Verification

Fields:

- Owner full name
- Role/title
- Organization registration optional
- Social/profile links
- Prior published work links
- Verification note
- Agreement to media policy

For independent reporters:

- Portfolio links
- Social/news profile
- Previous reporting examples
- Coverage location

Rationale:

The goal is not heavy KYC at MVP. The goal is enough signal to avoid spam,
impersonation and fake publisher accounts.

### Step 5: Free Plan Confirmation

Explain clearly:

```text
Your media house starts free.
You can prepare your profile, add up to two team members, create drafts and
submit verification. Public publishing and full analytics unlock after approval
and subscription.
```

Show limits:

- 1 organization
- 1 owner/admin
- 2 team members
- Drafts allowed
- Sample uploads allowed
- Minimal analytics
- No direct publishing yet

Rationale:

Users should not feel tricked. The free plan is useful, but clearly limited.

### Step 6: Dashboard Landing

After creation, land in the media dashboard.

First screen should show:

- Organization setup progress
- Verification status
- Subscription status
- Draft content
- Team count
- Upload limits
- Next recommended action

Example first action:

```text
Complete verification
```

Secondary actions:

- Create draft news post
- Upload sample clip
- Invite team member
- Preview public profile

## Media Dashboard

### Overview

Purpose:

Show the health of the media organization.

Content:

- Verification status
- Subscription status
- Monthly usage
- Recent drafts
- Recently published content
- Top content
- Pending actions

### Create News

Purpose:

Let reporters/editors create public-interest posts.

Fields:

- Headline
- Summary
- Body
- Category/topic
- Location
- Related Crox room optional
- Source links
- Images/videos
- Reporter credit
- Publish status

States:

- Draft
- Submitted for editor review
- Scheduled later
- Published
- Needs Crox review
- Rejected
- Hidden

### Clips

Purpose:

Upload short field videos and public updates.

Fields:

- Clip file
- Caption/title
- Location
- Related room optional
- Reporter credit
- Source/context note

Processing states:

- Uploading
- Processing
- Safety checks
- Ready
- Published
- Failed

### Room Coverage

Purpose:

Show which Crox rooms the media organization is covering.

Actions:

- Follow room
- Attach news post to room
- Attach clip to room
- Create coverage note
- View public discussion
- See room analytics

### Drafts

Purpose:

Let reporters prepare content before editor approval.

Actions:

- Continue editing
- Submit for review
- Assign editor
- Delete draft

### Published

Purpose:

Archive published media content.

Filters:

- Date
- Topic
- Location
- Reporter
- Room-linked
- Performance

### Analytics

Free analytics:

- Total views
- Top posts
- Basic room clicks
- Follower count

Paid analytics:

- Views by post
- Views by clip
- Unique viewers
- Read/watch time
- Completion rate
- Source-link clicks
- Room visits generated
- Comments generated
- Shares/copy link count
- Follows gained
- Topic performance
- Geography summary
- Team contribution summary
- Export later

Privacy rule:

Analytics should show aggregate behavior, not expose private user identities.

### Team

Purpose:

Manage people inside the media organization.

Free limit:

- 1 owner/admin
- 2 additional users

Paid:

- More seats based on plan

Roles:

- Owner: billing, settings, team, publish rights
- Admin: team/settings except ownership transfer and billing lock
- Editor: review and publish
- Reporter: create drafts and upload content
- Contributor: upload material but cannot publish
- Viewer: read-only

### Organization Settings

Fields:

- Public name
- Logo/banner
- Description
- Website/social links
- Contact email
- Coverage area
- Topics
- Verification documents/links
- Public profile preview

### Billing

Purpose:

Show plan, limits and upgrade path.

States:

- Free
- Trial
- Active
- Past due
- Cancelled

## Publishing Rules

### Direct To News

Allowed only when:

- Media organization is verified
- Subscription allows publishing
- Member has publish permission
- Content is not high-risk
- Upload processing is complete

### Review-Gated Publishing

Required when:

- Media organization is unverified
- Content is sensitive
- Content makes serious allegations
- Content includes minors/private individuals
- Content is reported repeatedly
- Organization has prior policy issues
- Free plan only allows review-gated posts

### Room Linking

Media content can link to a Crox room.

If linked:

- It appears in News.
- It can appear in the room under Media Coverage.
- Room visitors can open the media post.
- Media analytics can count room visits generated.

Media houses should not control the room itself.

They cannot:

- Delete citizen comments
- Hide public room evidence
- Change room policy
- Approve/reject room requests
- Ban users

## User Behavior Expectations

### Media Owner

Likely behavior:

- Wants to create organization quickly.
- Wants to understand whether Crox is worth paying for.
- Wants clear limits before subscribing.
- Wants to invite a small team.
- Wants to see reach and impact.

Product response:

- Keep onboarding short.
- Show a clear setup checklist.
- Let them draft before paying.
- Show plan limits honestly.
- Show upgrade only where useful.

### Editor

Likely behavior:

- Reviews reporter drafts.
- Checks source quality.
- Publishes under organization name.
- Watches performance.

Product response:

- Give a clean review queue.
- Show source links and room context.
- Make publish/reject actions explicit.
- Keep audit trail.

### Reporter

Likely behavior:

- Uploads clips from field.
- Creates short updates.
- Links content to rooms.
- Needs mobile-friendly upload.

Product response:

- Make upload fast.
- Show processing state.
- Save drafts automatically.
- Let them add location and room link without friction.

### Contributor

Likely behavior:

- Sends raw material.
- May not write full articles.

Product response:

- Simple upload flow.
- No publish permission.
- Editor receives material for review.

### Crox Admin

Likely behavior:

- Reviews media org applications.
- Checks legitimacy.
- Handles abuse and policy violations.
- Manages plans/limits.

Product response:

- Admin review queue.
- Organization profile summary.
- Risk flags.
- Approve/reject/suspend actions.
- Audit history.

## Admin Review Flow

Admin sees a queue:

- New media organizations
- Verification requests
- Plan abuse alerts
- Reported media content
- Suspended organization appeals

Admin actions:

- Approve organization
- Reject organization
- Request more information
- Verify organization
- Remove verification
- Suspend organization
- Restore organization
- Restrict direct publishing

Each action should require a reason and create an audit log.

## Notifications

Notify owner when:

- Organization created
- Verification submitted
- Verification approved
- Verification rejected
- More information requested
- Subscription activated
- Payment failed
- Team member accepted invite
- Publishing permission changed
- Organization suspended/restored

Notify team member when:

- Invited to organization
- Role changed
- Removed from organization
- Draft assigned
- Draft approved/published/rejected

Notify admin when:

- New verification request arrives
- Paid unverified org requests publishing
- Media content receives serious reports

## Suggested MVP

### Phase 1: Free Media House Workspace

- Create media organization
- Owner role
- Free limits
- Basic profile
- Coverage area
- Team up to three total users
- Draft news post
- Sample clip upload
- Admin review queue
- Basic status notifications

### Phase 2: Publishing

- Verified status
- Publish to News
- Attach media post to room
- Media Coverage section inside room
- Basic public media organization profile

### Phase 3: Subscription

- Plan limits
- Paid seats
- Full upload limits
- Billing state
- Upgrade prompts

### Phase 4: Analytics

- Views
- Unique viewers
- Clip watches
- Room visits generated
- Top posts
- Topic/location performance

### Phase 5: Newsroom Workflow

- Editor review
- Reporter assignment
- Internal notes
- Draft comments
- Content calendar later

## Product Guardrails

- Payment does not equal credibility.
- Verification does not equal every article is true.
- Media houses do not moderate public rooms.
- Direct publishing can be revoked.
- Sensitive claims can always require review.
- Free onboarding must be useful but limited.
- Analytics must be aggregate and privacy-safe.
- Team permissions must be organization-scoped.

## Clean Positioning

```text
Crox rooms organize public issues.
Media houses publish coverage around those rooms.
Moderators protect trust and safety.
Subscriptions fund professional newsroom tools, not influence.
```

## Final Recommendation

Build the free media-house onboarding first, with strict limits:

- One organization
- One owner/admin
- Two additional users
- Drafts and sample uploads
- Minimal analytics
- No full direct publishing until verified and plan allows it

This gives local media teams a reason to start without payment, while keeping
the real business value inside paid, approved media workspaces.
