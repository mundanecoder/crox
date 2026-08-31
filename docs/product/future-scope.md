# Future Scope

Future scope comes after the issue room model, moderation, evidence quality,
role governance and trust mechanics work.

## Profile Privacy and Username Controls

Users need profile privacy controls before public profiles are promoted widely.

Direction:

- Username is always public and cannot be hidden.
- Email visibility defaults to private and can be turned on from Settings.
- State and district visibility is configurable from Settings.
- Preferred languages visibility is configurable from Settings.
- Help note visibility is configurable from Settings.
- Participation intent visibility is configurable from Settings.
- Interest topics visibility is configurable from Settings.
- Created issue rooms visibility should apply only to approved public rooms.
- Pending, rejected and draft issue requests must stay private to the owner and
  authorized moderators/admins.
- Username changes must be backend-enforced and allowed at most once every 30
  days.

Implemented MVP slice:

- User profile privacy fields are stored on `users`.
- `username_updated_at` enforces the 30-day username-change limit.
- `/api/v1/users/me/settings` saves account and public-profile visibility
  settings.
- Public profile responses redact fields according to the saved visibility
  settings.

Implementation notes for later:

- Add a username-change ledger if support/audit needs more than the latest
  change timestamp.
- Add richer settings for notifications, blocked users, evidence attribution,
  data export and verified-role applications.

## Notifications

Implemented MVP slice:

- Users receive an in-app notification when they submit an issue request.
- Users receive an in-app notification when their issue request is approved or
  rejected.
- The app shell notification bell can load recent notifications, show unread
  count after opening and mark notifications read.

Remaining direction:

- Add notification preference settings.
- Add notifications for request assignment, evidence review, comments,
  challenges, help offers and watched-room activity.
- Add background delivery channels only after in-app notification rules are
  stable.

## Paid Invite-Only Discussion Rooms

Private invite-only discussion rooms are future paid functionality. They should
not be added to the MVP public issue flow yet.

Direction:

- Normal users cannot create private rooms by default.
- Paid entitlement, not general platform role, should unlock private-room
  creation.
- Admins may need operational access for safety/audit workflows, but moderators
  should not automatically enter private rooms without a report or escalation.
- Private rooms should have explicit membership, invite and visibility records.
- Public civic issue rooms must remain free.

Open product decisions:

- Whether private rooms must be linked to a public issue/request or can be
  standalone.
- Whether invites are by username, email, invite link or all three.
- Whether private rooms can later become public.
- How reports, safety review and evidence moderation work inside private rooms.

## AI Issue Shorts/Reels

Highly supported and verified issue rooms can later become AI-generated short
video summaries.

Rules:

- Only approved issue rooms are eligible.
- The issue must be verified or source-backed.
- Human review is mandatory.
- Privacy/legal review is mandatory.
- The short must link back to the full issue room.
- Verified facts and community claims must be separated.

## Issue-Linked Video Updates

Implemented MVP slice:

- Users can submit a vertical portrait video update against an approved public
  issue room.
- The public feed uses the product term "Clips", not reels/shorts.
- User-created video updates are published immediately.
- Backend stores file metadata, storage key, dimensions and review status in
  `issue_video_updates`.
- Public listing returns approved video updates; moderator-hidden/rejected videos
  are excluded.
- Approved video updates can be reported by signed-in users with a structured
  reason and optional context for moderators.
- Moderators/admins can approve, reject, hide or delete video updates with a
  required reason for hidden/rejected/deleted decisions.
- Deleted video updates write an audit event with the structured moderation
  reason.
- After submitting a video update, the creator is redirected to Feed and sees the
  published post directly.

Deferred:

- Moderator review UI for video updates.
- Article and photo-story content formats.
- Creator tools such as trimming, captions, reels-style editing and AI summaries.
- Engagement features such as shares, saves and video-specific support counts.

## News and Media Platform

Crox can later expand into a news and media platform after the issue-room
model, evidence workflow, moderation system and trust mechanics are stable.

This should not replace the civic issue workflow. The media layer should grow
out of verified issue rooms, reporter workflows and public-interest updates.

Possible media surfaces:

- Local, state, national and world news sections.
- Latest updates tied to approved issue rooms.
- Explainers based on verified evidence and official sources.
- Journalist/media contributor pages.
- Editorial collections around elections, governance, education, health,
  infrastructure, environment and public funds.
- Live update pages for major public-interest events.
- Newsletters and briefings.
- Audio/video explainers and verified short-form summaries.

Rules:

- Keep news and civic issue rooms connected where relevant.
- Separate reporting, opinion, community claims and verified evidence.
- Do not publish unverified accusations as news.
- Every article should have source provenance and editorial accountability.
- Moderation and legal review must exist before sensitive news coverage scales.
- User-generated updates should not automatically become news.
- World and national coverage should come later; start from issue-linked local
  and India public-interest reporting.

## Paid Media Subscriptions

Crox can later add paid subscriptions for the media/news layer.

This should be a media business model, not a paywall on core civic reporting
or the ability to raise public issues.

Detailed payment and partner revenue notes are maintained in
`docs/product/payment-and-revenue-model.md`.

Normal viewers and normal citizens should not be charged to read public issue
rooms, submit issue requests, support an issue, mark themselves affected, add
basic evidence, comment responsibly or follow public updates. Crox should keep
the public civic layer free so the platform does not become a paid complaint
desk or a paywalled public-interest record.

Possible paid subscription benefits:

- Premium explainers and deep-dive reports.
- Curated daily or weekly briefings.
- Subscriber-only newsletters.
- Advanced archive/search features.
- Topic or geography watchlists.
- Early access to editorial investigations.
- Ad-free media experience.
- Supporter badges for funding public-interest journalism.

Principles:

- Subscriptions must not block users from submitting issue requests.
- Subscriptions must not hide essential public-interest evidence needed for
  accountability.
- Paid access should fund better reporting, research, verification and
  editorial operations.
- Keep civic participation credits separate from paid subscriptions.
- Avoid pay-to-influence mechanics. Payment should not increase moderation
  power, issue visibility or evidence credibility.

Later product questions:

- Which content remains always public?
- Which content can be subscriber-only without weakening civic accountability?
- How are journalists/editors verified?
- What editorial standards apply to national and world coverage?
- Should subscription revenue help fund local reporting pools?

## Partner Onboarding and Revenue

Crox should support different onboarding flows for normal users and paid or
verified partner organizations. Normal users join with a lightweight account
and civic profile. Partner organizations go through verification, role
assignment, workspace setup and, where relevant, commercial onboarding.

Partner types:

- Media houses and newsroom partners.
- Independent journalists and creator-reporters.
- NGOs and civil society organizations.
- Legal aid groups and lawyer networks.
- Subject-expert organizations or professional associations.
- Colleges, universities, journalism schools and law clinics.
- Research groups, think tanks and civic data labs.
- CSR or foundation funders.
- Government or official responder teams, with strict neutrality safeguards.

Normal user flow:

1. Sign in.
2. Complete basic civic profile.
3. Choose state, district, language and interest topics.
4. Submit issue requests, evidence, comments and support.
5. Apply separately for any verified helper role if they want to contribute as
   a journalist, lawyer, expert, NGO member or local verifier.

Media house onboarding flow:

1. Organization application.
2. Verify organization identity: legal name, website, official email domain,
   editor/admin contact and public presence.
3. Create verified newsroom profile with logo, coverage areas, languages and
   beats.
4. Add reporter/editor accounts under the newsroom.
5. Assign newsroom permissions: attach coverage, publish updates, follow issue
   rooms, request evidence, create editorial collections and view newsroom
   analytics.
6. Commercial step: choose free pilot, paid newsroom workspace or enterprise
   partnership.
7. Editorial standards acknowledgement: source attribution, correction policy,
   conflict disclosure and no paid manipulation of issue visibility.

NGO or civil society onboarding flow:

1. Organization application.
2. Verify registration status where available, public website/social presence,
   field areas, districts served and responsible contact.
3. Declare work areas such as health, education, roads, sanitation, labour,
   environment, safety or legal aid.
4. Add team members and local volunteers.
5. Assign capabilities: offer help on issue rooms, submit field reports,
   coordinate volunteers, upload evidence, request legal/media/expert support
   and export impact summaries.
6. Commercial step: free verified partner, paid campaign workspace or
   foundation-funded program.
7. Conflict and safeguarding review, especially if working with affected people.

Legal organization or lawyer network onboarding flow:

1. Organization or individual legal-support application.
2. Verify Bar enrollment, official profile, practice areas and jurisdiction.
3. Declare whether support is free, low-cost, pro bono, referral-only or paid.
4. Assign capabilities: legal note, RTI support, complaint drafting, official
   notice guidance, issue-room legal assessment and verified legal updates.
5. Commercial step: normally not charged for public-interest volunteering; paid
   plans may apply only for organization dashboards, referral management or
   reporting tools.
6. Require conflict-of-interest disclosure before issue assignment.

Subject-expert onboarding flow:

1. Individual or organization application.
2. Verify qualification, experience, institution/company and public work.
3. Choose expert fields such as civil engineering, public health, education,
   urban planning, environment, flooding, sanitation, labour or public finance.
4. Assign capabilities: expert note, evidence review, issue severity input,
   technical explanation and public Q&A.
5. Commercial step: free verified expert participation first; paid institutional
   dashboards later for professional bodies or research groups.

College, university or civic lab onboarding flow:

1. Institution application.
2. Verify department, faculty coordinator and student program owner.
3. Create cohorts for journalism students, law students, policy students or
   civic volunteers.
4. Assign capabilities: supervised verification tasks, research briefs, RTI
   support, local issue mapping and impact reports.
5. Commercial step: paid civic lab program, training package or sponsored
   district research project.

CSR, foundation or sponsor onboarding flow:

1. Funder application.
2. Verify organization identity, funding intent and conflict risks.
3. Choose funding area: local reporting pool, legal aid pool, verification
   operations, civic data reports, district issue tracking or public-interest
   investigations.
4. Define public disclosure language for funding.
5. Commercial step: grant, sponsorship, annual program or research/reporting
   contract.
6. Hard rule: funders cannot control moderation, suppress issues, buy issue
   ranking, influence evidence credibility or receive private citizen data.

Government or official responder onboarding flow:

1. Official contact application.
2. Verify official email, designation, department and jurisdiction.
3. Assign official responder capability only for relevant issue rooms.
4. Allow official replies, status updates, document links and resolution notes.
5. Do not allow government responders to moderate citizen evidence, hide issue
   rooms or control issue visibility.
6. Commercial step, if any, should be limited to internal response dashboards
   and analytics, never public suppression or reputation management.

Revenue model:

- Normal viewers: free.
- Normal issue participation: free.
- Verified individual helpers: usually free.
- Media houses: paid newsroom workspace, analytics, issue discovery, reporter
  workflows, branded verified newsroom page and follow-up publishing tools.
- NGOs: paid campaign workspace, volunteer coordination, impact reporting and
  evidence review workflow for larger organizations.
- Colleges and civic labs: paid training, cohort management and supervised
  project dashboards.
- CSR and foundations: grants, reporting programs, district accountability
  funds, legal-aid funds and investigation support.
- Research users: paid anonymized trend reports and data exports where privacy
  rules allow.
- Premium readers later: paid briefings, newsletters, explainers and archives,
  without blocking public civic issue access.

Payment principles:

- Do not charge citizens to be heard.
- Do not sell issue visibility.
- Do not sell verification badges without review.
- Do not let partners pay to remove, suppress or bury criticism.
- Do not mix subscription status with civic credibility.
- Keep partner funding transparent where it touches public issue rooms.
- Keep private citizen evidence, identity and contact data protected.
- Money pays for tooling, verification, reporting, coordination, research and
  sustainability, not truth.

## Operating Model and MVP Requirements

Crox will not be sustainable as a purely charitable app if it must store media,
review evidence, moderate sensitive discussion, coordinate field work and
support verified partners. The free public layer should stay free for normal
citizens, but partner revenue should pay for the operating systems around the
public-interest network.

The business logic should be simple:

- Citizens create issues, add evidence, follow rooms and discuss for free.
- Partners pay for professional workflows, verification tools, dashboards,
  reporting, coordination, media publishing and operational support.
- Funding must never buy visibility, suppression, verdicts, verification or
  access to private citizen data.

Servers and storage:

- What Crox helps with: centralized storage for issue evidence, images, videos,
  documents, moderation records, news articles, partner workspaces and audit
  history. This lets citizens and partners keep one durable issue record instead
  of scattered WhatsApp messages, social posts and drive links.
- Who benefits: citizens get a stable public record; media houses and NGOs get
  reusable evidence libraries; legal and expert teams get preserved source
  material; Crox gets an auditable system.
- MVP requirements: private object storage for uploads, signed upload URLs,
  signed read URLs for private review, public read URLs only after approval,
  file type and size limits, virus/malware scanning path, media metadata,
  primary-image selection, video support with conservative limits, retention
  rules, database references for every file, and backup/restore procedures.

Moderation:

- What Crox helps with: a structured queue for issue requests, evidence,
  edits, help offers, reports and sensitive comments. Moderators should see
  context, risk, duplicate signals and prior decisions before approving
  anything public.
- Who benefits: citizens avoid spam and harassment; partners avoid publishing
  unreviewed accusations; Crox reduces legal and trust risk.
- MVP requirements: moderation queues by content type, approve/reject/needs
  more information states, reason notes, assigned reviewer, duplicate checks,
  edit-review workflow, hidden-until-approved issue changes, report/flag
  action, audit log, route access classification and admin-only backend
  enforcement.

Verification:

- What Crox helps with: separates "submitted", "approved for public display",
  "verified", "disputed" and "resolved". This avoids treating every upload or
  comment as proven fact.
- Who benefits: citizens get transparent trust labels; journalists and experts
  know what still needs work; legal teams can identify usable evidence.
- MVP requirements: evidence status per attachment, issue-level status separate
  from attachment status, source/provenance fields, reviewer notes, duplicate
  candidate linking, location confirmation, timestamp capture where available,
  verified/unverified labels in feed and room, and a public explanation of what
  each status means.

Legal risk:

- What Crox helps with: reduces defamation, privacy, contempt, doxxing,
  copyright and misinformation risk by keeping allegations, evidence and
  editorial claims separate.
- Who benefits: Crox, media partners, NGOs, experts and citizens all get a
  clearer boundary between public claim, verified fact and opinion.
- MVP requirements: legal-risk flag on issue requests, private sensitive proof,
  reject/hold reasons, takedown/report path, correction note path, source
  attribution, consent warning for uploads, no automatic publication of
  personal documents, moderator guidance for allegations against named people,
  and legal escalation queue for high-risk posts.

Field coordination:

- What Crox helps with: turns a public issue room into an action workspace where
  verified local people, NGOs, reporters, lawyers and experts can coordinate
  without exposing private citizen data publicly.
- Who benefits: affected people get practical help; partners avoid duplicated
  visits; media houses can follow live ground status; NGOs can manage volunteer
  coverage.
- MVP requirements: requested help types, approved help types, raise-hand
  buttons, private help-offer review, assignment status, partner notes,
  location/district filters, contact hidden by default, field update posts,
  checklist of needed proof, and admin ability to assign verified helpers to an
  issue.

Journalist and expert workflows:

- What Crox helps with: provides story discovery, evidence context, assignment,
  source tracking, expert notes and follow-up publishing around real public
  issues.
- Who benefits: media houses get issue leads and newsroom workflow; independent
  journalists get credible civic leads; experts get a controlled way to add
  technical context.
- MVP requirements: verified journalist/expert roles, partner profiles,
  beat/topic/location filters, claim-to-evidence view, request-more-proof
  action, expert note submission, reporter update submission, source links,
  conflict disclosure, newsroom/editor approval before branded publication, and
  public byline/organization labels.

Support:

- What Crox helps with: gives normal users and partners a path when uploads
  fail, approvals are delayed, accounts are restricted or evidence needs to be
  corrected.
- Who benefits: citizens are not left confused; paid partners get accountable
  service; moderators get fewer repeated direct messages.
- MVP requirements: support inbox or ticket table, issue-linked support
  requests, upload failure messaging, appeal path for rejected content,
  account restriction explanation, partner support priority, internal notes,
  status tracking and basic response SLA labels.

Security:

- What Crox helps with: protects private evidence, user identity, partner
  workspaces, admin decisions and upload infrastructure.
- Who benefits: citizens can safely report sensitive issues; partners can trust
  their workspace; Crox avoids preventable breaches.
- MVP requirements: Clerk-authenticated routes, backend role checks, no
  client-only security, least-privilege storage keys, signed uploads, CORS
  allow-list, private bucket defaults, webhook signature verification, audit
  logs for admin actions, rate limits for comments/uploads/reviews, secret
  management and basic incident response checklist.

Product development:

- What Crox helps with: turns partner needs into reusable platform modules
  instead of one-off service work. Paid partners should fund roadmap items that
  also improve the core civic system.
- Who benefits: Crox gets sustainability; partners get workflows; citizens get
  a better free product.
- MVP requirements: product backlog grouped by public layer, partner layer,
  moderation layer and data layer; feedback capture from partners; feature flag
  plan; analytics for funnel and moderation load; UAT checklist for 10-20
  private users; changelog; bug triage labels; and clear separation between MVP
  scope and later enterprise scope.

Trust and safety operations:

- What Crox helps with: creates the operating discipline for abuse prevention,
  accountability, suspension, appeals, repeat-offender handling and sensitive
  issue escalation.
- Who benefits: citizens get safer discussion; moderators get repeatable
  decisions; partners know the platform is not uncontrolled social posting.
- MVP requirements: community rules, comment warning, report comment/report
  issue actions, temporary suspension state, ban state, appeal state, reviewer
  decision notes, escalation categories, high-risk issue handling, user credit
  or rate-limit policy, and public labels for verified, disputed, under review
  and corrected content.

MVP requirements by partner flow:

- Normal citizens: free sign-in, civic profile, issue submission, two or more
  required evidence images for approval, optional video/document uploads,
  choose public name or "Crox user", support/affected actions, comments,
  issue-following, edit requests that go back to review, delete request before
  or after approval with safe audit behavior, and clear status feedback.
- Media houses: organization application, verified newsroom profile, reporter
  and editor seats, issue discovery by geography/topic, save/follow rooms,
  attach newsroom updates, request evidence, assign internal reporters, publish
  approved follow-ups, newsroom analytics and paid workspace billing.
- Independent journalists: individual verification, published-work proof,
  beat/location profile, ability to raise hand for coverage, submit reporter
  updates, request public records/evidence, disclose conflicts and show a
  verified journalist badge only after review.
- NGOs and civil society groups: organization verification, districts served,
  volunteer/team seats, help-offer workflow, field report submission, affected
  people coordination notes, impact export, campaign workspace and paid plan
  only for larger coordination/reporting needs.
- Legal aid groups and lawyers: credential verification, jurisdiction/practice
  areas, free/pro-bono/paid disclosure, conflict declaration, issue assignment,
  private legal note, RTI/complaint/document guidance and public legal update
  only after approval.
- Subject experts and professional bodies: qualification proof, expertise tags,
  location coverage, expert note workflow, evidence review action, severity
  input, public technical explanation, conflict disclosure and institutional
  dashboard later.
- Colleges, universities and civic labs: institution verification, faculty
  coordinator, student cohorts, supervised tasks, local issue mapping, research
  briefs, verification assignments and training/program billing.
- CSR and foundations: funder verification, declared funding area, public
  funding disclosure, grant/program setup, impact reporting and hard controls
  preventing ranking, moderation or evidence influence.
- Government and official responders: official email verification, department
  and jurisdiction, official response capability, document/status links,
  resolution notes and strict limits preventing moderation, suppression or
  private citizen data access.

## Special Role Onboarding

Crox should later support verified public-help roles without mixing them with
platform permission roles. A verified lawyer, journalist, subject expert, NGO
member or local verifier can help issue rooms, but that does not automatically
make the person a moderator or admin.

MVP role states:

- Unverified applicant.
- Submitted for review.
- Verified helper.
- Rejected.
- Suspended.

General questions for every role application:

- Full name and preferred public display name.
- City, district and state.
- Role being requested.
- Issue topics and locations they can help with.
- Languages.
- Availability: urgent only, occasional, weekly or regular.
- Whether they can help online, locally or both.
- Short bio.
- Conflict-of-interest declaration.
- Agreement to Crox community and accountability rules.
- Consent that private proof documents are reviewed only by Crox admins or
  authorized reviewers.

Lawyer or legal-support application:

- Bar Council enrollment number.
- State Bar Council.
- Practice areas such as civil, PIL, consumer, land, labour, RTI,
  environmental, criminal or public-benefit work.
- Years of practice.
- Courts, districts or states where they usually work.
- Whether they can offer free initial guidance.
- Whether they can draft notices, RTIs, complaints or public representations.
- Conflicts with government bodies, contractors, political groups or companies.
- Proof: Bar ID or enrollment certificate, professional profile, law-firm page,
  court profile, public case reference, letterhead or business card.

Journalist or media contributor application:

- Media organization or independent status.
- Beat: civic, politics, environment, roads, education, health, crime or local
  public-interest reporting.
- Coverage location.
- Published work links.
- Whether they can visit the issue location.
- Whether they can contact officials.
- Whether they can protect citizen identity when needed.
- Proof: press ID if available, published article/video links, organization
  profile, editor/reference contact or journalism social profile.

Subject expert application:

- Expert field such as engineering, medicine, teaching, urban planning,
  environment, flooding, roads, sanitation or public finance.
- Qualification and institution/company.
- Years of experience.
- Issue types they can verify.
- Whether they can review photos, videos and documents.
- Whether they can provide a written expert note.
- Whether they can appear publicly as an expert on an issue room.
- Proof: degree, certificate, license, institution profile, published work,
  project portfolio, professional membership or LinkedIn profile.

NGO or volunteer group application:

- Organization name.
- Applicant role in the organization.
- Registration status.
- Work areas.
- Districts or states served.
- Team size.
- Whether they can do ground verification.
- Whether they can help affected people directly.
- Whether they can coordinate with authorities, lawyers, media or experts.
- Proof: registration certificate if available, website, social page, past
  campaign proof, reports, news links or reference contact.

Local verifier or citizen reporter application:

- Locality and district.
- How close they are to the issue area.
- What they can verify: photos, videos, location, affected people count or
  official response.
- Whether they can safely visit the place.
- Preferred contact method.
- Whether they want their public name hidden.
- Proof: recent local evidence uploads, optional social profile or local
  context note. Heavy ID checks should not be required for MVP unless abuse
  becomes a problem.

Government or official contact application:

- Department.
- Designation.
- Office location.
- Official email.
- Whether they can respond officially or only informally.
- Issue types they can handle.
- Proof: official email verification, government directory link, department ID
  or appointment/order proof.

Product rules:

- Proof documents must be private by default.
- Public profile privacy is an MVP account setting. Private profiles expose only
  the stable public handle/display shell and hide contact fields, location,
  profile notes, tags, contribution counts and issue-room lists from public
  visitors.
- Public profile follows are an MVP social signal for public profiles. A user
  can follow or unfollow another public profile, but private profiles do not
  accept follows until a later follow-request workflow exists.
- Issue-room community signals are lightweight feedback during the first 24
  hours after room approval. Signals can say an issue looks accurate, was seen
  locally, needs more evidence, might be false, is a duplicate or contains
  sensitive/private information. Signals are not takedown votes; formal reports
  and moderator actions stay separate.
- A user can hold multiple verified helper roles.
- Role verification should be separate from issue-specific help assignment.
- A normal user can still raise their hand for a help slot on a specific issue,
  but public assignment requires moderator/admin approval.
- Verified helpers should be filterable by location, topic and role.
- Badges can be public, but sensitive credentials should stay private.
- Abuse, conflicts or false credentials should support suspension without
  deleting historical issue-room activity.
