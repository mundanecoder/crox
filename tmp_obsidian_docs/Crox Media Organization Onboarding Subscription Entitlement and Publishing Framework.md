# Crox Media Organization Onboarding, Subscription, Entitlement and Publishing Framework

Consolidated product and system-design discussion.

## 1. Core Product Principle

Crox should treat a media house as an organization-level product, not merely as an individual user profile. The product should support media-organization onboarding, team membership, verification, editorial workflows, room coverage, publishing, analytics, billing, and enforcement.

The correct sequence is: first establish what the media organization is and onboard it; only after that should the platform evaluate what the organization can access based on verification, subscription, role, usage, and enforcement status.

## 2. Recommended Overall Flow

1. Create media organization.
2. Complete organization profile.
3. Add team members.
4. Define operating model and coverage area.
5. Explore and link civic issue rooms.
6. Create drafts and upload content.
7. Submit verification if desired or required.
8. Assign the organization to the Free plan by default.
9. Calculate entitlements.
10. Apply feature and usage restrictions.
11. Offer paid upgrades when the organization needs scale or advanced workflow.

## 3. What Onboarding Should Establish

- Organization name
- Organization type
- Website and social links
- Logo, banner, and public description
- Headquarters or operating location
- Districts, states, or regions covered
- Languages published
- Team size
- Operating model
- Primary contact person
- Editorial focus and topics
- Coverage categories
- Verification information and supporting documents
- Team members and invitations
- Initial rooms or civic issues the organization intends to cover

## 4. Organization Types

- Local media house
- Digital publication
- Independent reporter
- Student media
- Civic collective
- NGO media desk
- Community publication
- Investigative team
- Regional-language publisher
- Freelance media studio
- Other

## 5. Operating Models

- Solo operator
- Small team
- Traditional newsroom
- Distributed contributors
- Institutional media team
- Community-run publication

## 6. Separate Organization State Dimensions

Do not use one large organization-status enum to represent every condition. Keep separate dimensions so that payment, verification, and enforcement do not become tightly coupled.

Lifecycle status:

- draft
- active
- archived

Verification status:

- not_submitted
- pending
- verified
- rejected
- revoked

Subscription status:

- free
- trial
- active
- past_due
- cancelled

Enforcement status:

- normal
- publishing_restricted
- content_review_required
- suspended
- appeal_pending
- restored

## 7. Why These States Must Be Separate

A paid organization may still be unverified. A verified organization may be on the Free plan. A subscribed organization may be suspended. Payment must never override moderation, safety, verification, or credibility decisions.

Verification and subscription are independent. Suspension must override all paid entitlements.

## 8. Main Domain Objects

- User
- MediaOrganization
- OrganizationMembership
- OrganizationInvitation
- OrganizationProfile
- VerificationApplication
- Subscription
- Plan
- EntitlementSet
- UsageCounter
- OrganizationSettings
- AuditLog
- MediaContent
- ContentRevision
- ContentSource
- ContentRoomLink
- EditorialReview
- PlatformReview
- ContentReport
- Correction
- CoverageWatchlist
- AnalyticsSnapshot
- Notification

## 9. Platform Roles vs Organization Roles

Platform roles and media-organization roles should be separate systems.

Platform roles:

- citizen
- media_member
- moderator
- platform_admin
- trust_reviewer
- billing_admin

Organization roles:

- owner
- admin
- editor
- reporter
- contributor
- viewer

## 10. Suggested Organization Role Permissions

Owner:

- Complete control
- Billing
- Verification
- Team management
- Settings
- Deletion

Admin:

- Manage team
- Settings
- Content
- Organization operations

Editor:

- Review
- Approve
- Schedule
- Edit
- Publish team content

Reporter:

- Create drafts
- Upload sources
- Submit content
- Link rooms

Contributor:

- Create and submit assigned content with limited access

Viewer:

- Read organization content and analytics available to them

## 11. Free and Paid Philosophy

Free should enable identity, participation, experimentation, and a meaningful basic publishing loop. Paid should unlock scale, operational efficiency, collaboration, storage, automation, analytics, monitoring, and integrations.

Do not make the Free plan so restrictive that the organization cannot understand the value of Crox.

## 12. Features That Should Not Be Paywalled

- Creating a media organization
- Basic public organization profile
- Submitting verification
- Basic room discovery
- Basic room linking
- Basic civic participation
- Corrections and appeals
- Basic safety and moderation processes
- Basic ability to create drafts
- Basic ability to publish within controlled limits
- Basic credibility and public-interest participation

Payment must not buy truth, credibility, verification, moderation power, guaranteed reach, front-page placement, suppression of criticism, or immunity from enforcement.

## 13. What Paid Plans Should Actually Unlock

- Higher publishing limits
- More team members
- More storage
- Longer videos
- Higher file-size limits
- Advanced editorial workflow
- Scheduling
- Approval chains
- Advanced analytics
- Historical analytics
- Exports
- Coverage monitoring
- Saved room watchlists
- Alerts
- Bulk AI processing
- API and webhooks
- Embeds and integrations
- Advanced branding
- Full archive and bulk download
- Priority operational support

## 14. Recommended Free Plan

- One media organization per user
- Up to 2 additional team members
- Basic organization profile
- Basic roles
- Limited drafts
- Limited monthly articles
- Limited monthly field updates
- Limited clips
- Basic room discovery and linking
- Basic analytics
- Small storage allocation
- Short video duration
- Limited AI operations
- Manual or review-gated publishing depending on verification
- Basic support

## 15. Recommended Paid Plan Dimensions

- Organization member seats
- Monthly article quota
- Monthly clip quota
- Monthly field-update quota
- Video duration
- Maximum upload size
- Storage capacity
- Publishing frequency
- Scheduling availability
- Editorial workflow depth
- Advanced analytics
- Analytics retention
- Analytics export
- Saved coverage rooms
- Monitoring alerts
- AI operation quota
- Bulk AI processing
- API access
- Webhook access
- Embed access
- Archive retention
- Branding controls

## 16. Publishing Access Matrix

Publishing should depend on more than subscription.

Unverified + Free:

- Review-gated or highly limited publishing

Verified + Free:

- Limited publishing within monthly quotas

Unverified + Paid:

- Still review-gated; payment does not bypass verification

Verified + Paid:

- Broader publishing capabilities subject to policy and usage limits

Restricted organization:

- Publishing limited or forced through review

Suspended organization:

- Publishing blocked regardless of payment

Sensitive claims or high-risk content:

- Platform review may still be required

## 17. Suggested Initial Free Publishing Limits

- 3 articles per month
- 5 field updates per month
- 3 clips per month
- Short video duration
- Limited storage
- Sensitive or high-risk content always review-gated
- No unlimited direct publishing for unverified organizations

## 18. Content Types

- Article
- Short clip
- Field update
- Image story
- Source explainer
- Document or evidence explainer
- Live coverage
- Correction
- Editorial series
- Interview or statement

## 19. Content Lifecycle

- Draft
- Submitted
- Editor approved
- Crox review
- Approved
- Scheduled
- Published
- Updated
- Archived
- Rejected
- Needs revision
- Hidden
- Restricted
- Removed
- Under investigation

## 20. Two Separate Review Systems

Keep organization editorial review separate from Crox platform review.

Organization editorial review checks:

- Internal quality
- Accuracy
- Style
- Readiness

Crox platform review checks:

- Safety
- Policy
- Civic integrity
- Misinformation risk
- Abuse
- Platform rules

## 21. Room Coverage as a Core Differentiator

Room Coverage should be a first-class Crox feature rather than a generic CMS category. Media organizations should be able to discover civic issue rooms, link their coverage to rooms, track their coverage history, and understand which public issues they are covering.

Media organizations should be able to:

- Discover rooms
- Link content to rooms
- Follow rooms
- Create saved watchlists
- View coverage history
- Monitor topics and districts
- Receive alerts
- See room-level performance
- View organization coverage across regions and topics

Media organizations must not control, own, suppress, or moderate civic rooms merely because they cover them.

## 22. Editorial Dashboard

- Overview
- Drafts
- Submitted content
- Editorial review queue
- Scheduled content
- Published content
- Rejected or revision-required content
- Corrections
- Sources
- Room coverage
- Analytics
- Team
- Settings
- Billing
- Notifications

## 23. Analytics: Free vs Paid

Free analytics should help organizations understand whether the platform is useful. Paid analytics should help them operate and make decisions professionally.

Free analytics:

- Total views
- Content count
- Basic follower count
- Top content
- Basic room clicks
- Basic monthly summary

Paid analytics:

- Per-content performance
- Unique viewers
- Read time
- Watch time
- Completion rate
- Shares
- Source clicks
- Follows
- Room visits
- Topic analysis
- Geography
- Team performance
- Historical data
- Exports
- Scheduled reports

## 24. Coverage Intelligence: Free vs Paid

Free:

- Basic room discovery
- Basic room linking
- Limited saved rooms

Paid:

- Larger watchlists
- District and topic monitoring
- Alerts
- Coverage gaps
- Historical coverage analysis
- Recommendations
- Advanced room analytics

## 25. AI Capabilities

Free:

- Limited summarization
- Tagging
- Transcription
- Formatting
- Content assistance

Paid:

- Higher monthly operation limits
- Bulk processing
- Batch transcription
- Source extraction
- Advanced content workflows
- Automated reporting
- Larger processing quotas

AI should be metered by operation count, processing volume, file size, duration, or compute cost rather than only by a vague feature lock.

## 26. Storage and Video Restrictions

Free:

- Lower storage
- Smaller file size
- Shorter videos
- Limited retention
- Limited processing

Paid:

- Higher storage
- Larger uploads
- Longer videos
- HD variants
- Original retention
- Bulk upload
- Archive access
- More processing capacity

## 27. Collaboration Restrictions

Free:

- Small team
- Basic invitations
- Basic ownership

Paid:

- More seats
- Comments
- Mentions
- Internal notes
- Assignments
- Approval chains
- Workload views
- Editorial calendar
- Team-level analytics

## 28. Branding and Public Profile

Free:

- Name
- Logo
- Description
- Basic profile

Paid:

- Banner
- Richer profile
- Editorial policy page
- Corrections page
- Featured coverage
- Custom call-to-action
- Embeds
- Advanced presentation controls

## 29. Archive and Integrations

Free:

- Limited archive
- Basic Crox access

Paid:

- Full searchable archive
- Original media retention
- Bulk export
- API
- Webhooks
- RSS
- CMS integrations
- Embeds
- External analytics integrations

## 30. Entitlement Engine

Do not hardcode plan checks directly inside every API route. Use a central entitlement or policy engine.

Example conceptual check:

```text
policy_engine.check(
  subject=user,
  organization=org,
  action="media.content.publish",
  resource=content
)
```

The engine should evaluate:

- Organization state
- User role
- Verification
- Subscription
- Usage
- Content type
- Resource sensitivity
- Enforcement status

## 31. Suggested Entitlement Keys

- organization.max_count
- organization.max_members
- organization.max_storage_bytes
- content.max_monthly_articles
- content.max_monthly_clips
- content.max_monthly_field_updates
- content.max_video_duration
- content.max_file_size
- publishing.direct_publish
- publishing.max_monthly_published_items
- publishing.scheduling
- publishing.editorial_workflow
- analytics.basic
- analytics.advanced
- analytics.historical
- analytics.export
- coverage.max_saved_rooms
- coverage.advanced_discovery
- coverage.alerts
- ai.monthly_operations
- ai.bulk_processing
- integrations.api_access
- integrations.webhooks
- integrations.embeds
- archive.max_retention_days
- team.max_editors

## 32. Correct Enforcement Order

1. Check whether the organization exists and is active.
2. Check whether the user belongs to the organization.
3. Check the user's organization role.
4. Check enforcement status.
5. Check verification requirements.
6. Check subscription and plan entitlements.
7. Check usage limits.
8. Check content-specific policy restrictions.
9. Allow, review-gate, restrict, or deny the action.

## 33. Example Publishing Decision

A publishing request should conceptually follow this logic:

```text
Organization active
AND user has publishing permission
AND organization is not suspended
AND verification permits the content type
AND plan quota is available
AND content passes required review policy
```

This makes publishing a policy decision rather than a simple paid/free boolean.

## 34. Product Positioning

Free:

- Become a media organization on Crox.
- Identity, participation, experimentation, and limited publishing.

Paid:

- Operate a professional media workflow on Crox.
- Scale, workflow, storage, automation, analytics, monitoring, and integrations.

Trust and credibility are earned through verification, behavior, accuracy, transparency, and platform processes, not purchased through a subscription.

## 35. Final Recommended Mental Model

Onboarding answers:

- Who is this media organization?
- What does it do?
- Who belongs to it?
- What does it cover?
- Can it be verified?

Entitlements answer:

- What is this organization allowed to do under its current plan, role, usage, verification, and enforcement state?

Publishing policy answers:

- Is this specific content allowed to be published directly, sent for review, restricted, or blocked?

These three systems should remain separate but work together.

## 36. Final Architecture Summary

The recommended architecture is:

```text
Onboarding
-> Organization Created
-> Profile and Team Setup
-> Verification Evaluation
-> Free Plan Assignment
-> Entitlement Calculation
-> Feature-Level Enforcement
-> Upgrade for Scale
```

This provides a clean foundation for pricing experiments, future plans, enterprise overrides, trials, add-ons, usage-based limits, verification workflows, and moderation enforcement.
