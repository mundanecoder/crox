/* eslint-disable @next/next/no-img-element -- Public issue images use short-lived signed storage URLs. */
import { notFound } from "next/navigation";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  FileText,
  Gavel,
  HandHeart,
  MapPin,
  MessageSquare,
  Scale,
  ShieldCheck,
  UserCheck,
  Video,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { CroxAppShell } from "@/components/app/crox-app-shell";
import { ContentReportButton } from "@/components/app/content-report-button";
import { DiscussionInfoButton } from "@/components/app/discussion-info-button";
import { IndiaIssueMap } from "@/components/app/india-issue-map";
import { IssueDiscussionThread } from "@/components/app/issue-discussion-thread";
import { IssueActionBar } from "@/components/app/issue-action-bar";
import { IssueChallengeComposer } from "@/components/app/issue-challenge-composer";
import { IssueCommentComposer } from "@/components/app/issue-comment-composer";
import { IssueHelpPanel } from "@/components/app/issue-help-panel";
import { IssueRoomClips } from "@/components/app/issue-room-clips";
import { IssueSignalsPanel } from "@/components/app/issue-signals-panel";
import { IssueSupportButton } from "@/components/app/issue-support-button";
import { RoomInteractionPanel } from "@/components/app/room-interaction-panel";
import { Button } from "@/components/ui/button";
import { getIssueBySlug, issueToRoom } from "@/lib/crox-issues";
import { listIssueVideoUpdates } from "@/lib/crox-video-updates";

export default async function IssueRoomPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const publicIssue = await getIssueBySlug(slug).catch(() => null);

  if (!publicIssue) notFound();

  const issue = issueToRoom(publicIssue);
  const videoUpdates = await listIssueVideoUpdates(slug).catch(() => []);

  return (
    <CroxAppShell rightRail={<IssueRoomRightRail issue={issue} />}>
      <article className="w-full">
        <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8 sm:px-6">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">{issue.topic} issue room</p>
              <h1 className="mt-1 max-w-3xl font-serif text-2xl font-semibold leading-tight sm:text-3xl">{issue.title}</h1>
            </div>
            <ContentReportButton compact targetId={issue.slug} targetType="issue" />
          </div>
          <p className="mt-2 flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden="true" />
            {issue.scope} · {issue.location} · {issue.coordinates}
          </p>
          <p className="mt-2 text-xs font-semibold text-muted-foreground">
            Created by{" "}
            {issue.creatorProfileIsPublic ? (
              <Link
                href={`/profiles/${issue.createdByHandle}`}
                className="text-foreground transition hover:text-brand"
              >
                {issue.createdBy}
              </Link>
            ) : (
              <span className="text-foreground">{issue.createdBy}</span>
            )}{" "}
            · {issue.creatorRole}
          </p>
        </header>

        <RoomJumpNav />

        <section id="overview" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          {issue.image ? (
              <div className="mb-5 overflow-hidden rounded-xl border border-border/35 bg-muted/20 dark:border-white/8">
              <img
                src={issue.image}
                alt=""
                className="aspect-[16/8] w-full object-cover"
              />
            </div>
          ) : null}

          <p className="max-w-3xl text-sm leading-6 text-muted-foreground">{issue.summary}</p>

          <CaseFileSummary issue={issue} clipCount={videoUpdates.length} />

          <div className="mt-5">
            <IssueActionBar metrics={issue} />
          </div>
        </section>

        <RoomInteractionPanel issue={publicIssue} />

        <IssueSignalsPanel
          slug={publicIssue.slug}
          windowEndsAt={publicIssue.signal_window_ends_at}
        />

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <IssueChallengeComposer slug={issue.slug} />
        </section>

        <section id="status" className="scroll-mt-28 grid items-start gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-2 dark:border-white/8 sm:px-6">
          <Panel title="Room progress" icon={CheckCircle2}>
            <div className="space-y-3">
              {issue.progress.map((item, index) => (
                <div key={item} className="flex gap-3 text-sm">
                  <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-brand/10 text-xs font-bold text-brand">
                    {index + 1}
                  </span>
                  <span className="leading-6 text-muted-foreground">{item}</span>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Accountable parties" icon={ShieldCheck}>
            <div className="flex flex-wrap gap-2">
              {issue.accountable.map((item) => (
                <span key={item} className="rounded-full bg-muted/55 px-3 py-2 text-xs font-bold">
                  {item}
                </span>
              ))}
            </div>
          </Panel>

          <Panel title="Help needed" icon={Scale} id="help">
            <IssueHelpPanel
              slug={issue.slug}
              helpTypes={issue.helpNeeded}
              assignments={issue.helpAssignments}
            />
          </Panel>

          <Panel title="Upcoming action" icon={CalendarClock}>
            {issue.meeting ? (
              <div className="rounded-xl bg-background/64 p-4 ring-1 ring-border/20 dark:ring-white/8">
                <p className="text-xs font-bold uppercase tracking-[0.14em] text-brand">
                  {issue.meeting.status}
                </p>
                <h3 className="mt-2 text-sm font-bold">{issue.meeting.title}</h3>
                <p className="mt-1 text-xs font-semibold text-muted-foreground">
                  {issue.meeting.time}
                </p>
              </div>
            ) : (
              <p className="text-sm leading-6 text-muted-foreground">
                Online meetup proposed for affected citizens, local moderators, legal aid, and topic experts.
              </p>
            )}
            <Button className="mt-4 bg-brand text-primary-foreground hover:bg-brand/90">
              Join the discussion
            </Button>
          </Panel>
        </section>

        <section id="evidence" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                Evidence board
              </p>
              <h2 className="mt-1 text-base font-bold">What is verified, and what still needs proof.</h2>
            </div>
            <FileText className="size-5 text-brand" aria-hidden="true" />
          </div>

          <div className="grid gap-3">
            {!issue.evidenceItems?.length ? (
              <div className="border-t border-border/35 py-4 text-sm text-muted-foreground dark:border-white/8">
                No reviewed evidence has been published for this room yet.
              </div>
            ) : null}

            {issue.evidenceItems?.map((item) => (
              <div
                key={`${item.label}-${item.status}`}
                className="flex items-start justify-between gap-4 border-t border-border/35 py-4 dark:border-white/8"
              >
                <div className="min-w-0">
                  <p className="text-sm font-bold">{item.label}</p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">{item.detail}</p>
                </div>
                <EvidenceBadge status={item.status} />
              </div>
            ))}
          </div>
        </section>

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                Reviewed evidence
              </p>
              <h2 className="mt-1 text-base font-bold">
                Approved files attached to this issue.
              </h2>
            </div>
            <span className="rounded-full bg-brand/10 px-2.5 py-1 text-xs font-bold text-brand">
              {issue.evidence} verified
            </span>
          </div>

          {!issue.evidenceFiles?.length ? (
            <div className="border-t border-border/35 py-4 text-sm text-muted-foreground dark:border-white/8">
              No evidence files have been verified for public view yet.
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {issue.evidenceFiles.map((file) => (
                <article
                  key={file.id}
                  className="overflow-hidden border-t border-border/35 pt-4 dark:border-white/8"
                >
                  <div className="overflow-hidden rounded-xl bg-background/50">
                    <EvidenceFileMedia file={file} />
                  </div>
                  <div className="pt-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-bold">{file.fileName}</p>
                        <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
                          {file.contentType} · {formatBytes(file.sizeBytes)}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <IssueSupportButton
                          kind="evidence"
                          targetId={file.id}
                          initialCount={file.support}
                        />
                        <EvidenceBadge status="Verified" />
                      </div>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <h2 className="mb-4 text-sm font-bold">Expert and lawyer updates</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {issue.legalUpdate ? (
              <div className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
                <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-brand">
                  <Gavel className="size-3.5" aria-hidden="true" />
                  {issue.legalUpdate.lawyer}
                </p>
                <h3 className="mt-3 text-sm font-bold">{issue.legalUpdate.title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  {issue.legalUpdate.detail}
                </p>
              </div>
            ) : null}

            {issue.expertUpdate ? (
              <div className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
                <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.16em] text-brand">
                  <ShieldCheck className="size-3.5" aria-hidden="true" />
                  {issue.expertUpdate.expert}
                </p>
                <h3 className="mt-3 text-sm font-bold">{issue.expertUpdate.title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  {issue.expertUpdate.detail}
                </p>
              </div>
            ) : null}

            {!issue.legalUpdate && !issue.expertUpdate
              ? issue.experts.map((expert) => (
                  <div key={expert} className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
                    <p className="text-sm font-bold">{expert}</p>
                    <p className="mt-2 text-sm leading-6 text-muted-foreground">
                      Initial review pending. Verified notes will separate facts, assumptions, legal options, and next evidence required.
                    </p>
                  </div>
                ))
              : null}
          </div>
        </section>

        {issue.activity?.length ? (
          <section id="timeline" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
            <h2 className="mb-4 text-sm font-bold">Room activity</h2>
            <div className="space-y-3">
              {issue.activity.map((item) => (
                <div key={`${item.label}-${item.time}`} className="flex gap-3 text-sm">
                  <span className="mt-1 flex size-2.5 shrink-0 rounded-full bg-brand shadow-[0_0_16px_color-mix(in_oklch,var(--brand)_45%,transparent)]" />
                  <div className="min-w-0">
                    <p className="font-bold">{item.label}</p>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {item.time} · {item.status}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>
        ) : null}

        <section id="challenges" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                Challenges
              </p>
              <h2 className="mt-1 text-base font-bold">
                Reviewed concerns about this issue.
              </h2>
            </div>
            <span className="rounded-full bg-muted/45 px-2.5 py-1 text-xs font-bold text-muted-foreground">
              {issue.challenge} verified
            </span>
          </div>

          {!issue.challenges?.length ? (
            <div className="rounded-xl bg-muted/20 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              No verified challenges have been published for this room.
            </div>
          ) : (
            <div className="grid gap-3">
              {issue.challenges.map((challenge) => (
                <article
                  key={challenge.id}
                  className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
                >
                  <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <AlertTriangle className="size-3.5 text-brand" aria-hidden="true" />
                    <span className="font-bold text-foreground">{challenge.reason}</span>
                    <span>·</span>
                    <span>{challenge.time}</span>
                  </div>
                  <p className="mt-2 text-sm leading-6 text-foreground">
                    {challenge.details}
                  </p>
                  {challenge.evidenceNote ? (
                    <p className="mt-3 rounded-lg bg-background/70 p-3 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                      Evidence: {challenge.evidenceNote}
                    </p>
                  ) : null}
                </article>
              ))}
            </div>
          )}
        </section>

        <section id="discussion" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                Discussion
              </p>
              <h2 className="mt-1 text-base font-bold">Comments tied to this issue room.</h2>
            </div>
            <DiscussionInfoButton />
          </div>

          <IssueCommentComposer slug={issue.slug} />

          <IssueDiscussionThread comments={issue.comments ?? []} slug={issue.slug} />
        </section>

        <section id="clips" className="scroll-mt-28 border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
          <IssueRoomClips issueSlug={issue.slug} clips={videoUpdates} />
        </section>

        <div id="map" className="scroll-mt-28 px-4 py-5 pb-24 sm:px-6">
          <IndiaIssueMap focusSlug={issue.slug} issues={[issue]} />
        </div>
      </article>
    </CroxAppShell>
  );
}

function IssueRoomRightRail({ issue }: { issue: ReturnType<typeof issueToRoom> }) {
  return (
    <div className="space-y-3">
      <section className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/25 dark:ring-white/8">
        <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-brand">
          <ShieldCheck className="size-3.5" aria-hidden="true" />
          Room status
        </div>
        <h2 className="mt-2 text-sm font-semibold">{issue.status}</h2>
        <p className="mt-1.5 text-[13px] leading-5 text-muted-foreground">
          This room is public because the original request was approved by moderation.
        </p>
      </section>

      <section className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/25 dark:ring-white/8">
        <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-brand">
          <MapPin className="size-3.5" aria-hidden="true" />
          Location
        </div>
        <h2 className="mt-2 text-sm font-semibold">{issue.location}</h2>
        <p className="mt-1.5 text-[13px] leading-5 text-muted-foreground">
          {issue.scope} · {issue.coordinates}
        </p>
      </section>

      <section className="rounded-xl bg-brand/10 p-3 ring-1 ring-brand/15">
        <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-brand">
          <FileText className="size-3.5" aria-hidden="true" />
          Needs now
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {issue.needs.map((item) => (
            <span
              key={item}
              className="rounded-lg bg-background/65 px-2.5 py-1.5 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8"
            >
              {item}
            </span>
          ))}
        </div>
      </section>
    </div>
  );
}

const roomJumpLinks = [
  { href: "#overview", label: "Overview", icon: ShieldCheck },
  { href: "#status", label: "Status", icon: CheckCircle2 },
  { href: "#evidence", label: "Evidence", icon: FileText },
  { href: "#discussion", label: "Discussion", icon: MessageSquare },
  { href: "#clips", label: "Clips", icon: Video },
  { href: "#map", label: "Map", icon: MapPin },
];

function RoomJumpNav() {
  return (
    <nav
      aria-label="Issue room sections"
      className="sticky top-[5.35rem] z-10 border-b border-border/35 bg-background/86 px-4 py-2 backdrop-blur-xl dark:border-white/8 sm:px-6"
    >
      <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
        {roomJumpLinks.map(({ href, label, icon: LinkIcon }) => (
          <a
            key={href}
            href={href}
            className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-lg bg-muted/22 px-3 text-xs font-bold text-muted-foreground ring-1 ring-border/20 transition hover:bg-brand/10 hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand dark:ring-white/8"
          >
            <LinkIcon className="size-3.5" aria-hidden="true" />
            {label}
          </a>
        ))}
      </div>
    </nav>
  );
}

function CaseFileSummary({
  issue,
  clipCount,
}: {
  issue: ReturnType<typeof issueToRoom>;
  clipCount: number;
}) {
  const summaryItems = [
    {
      label: "Affected",
      value: issue.affected,
      detail: "people marked affected",
      icon: HandHeart,
    },
    {
      label: "Watching",
      value: issue.supporters,
      detail: "following updates",
      icon: UserCheck,
    },
    {
      label: "Evidence",
      value: String(issue.evidence),
      detail: "approved files",
      icon: FileText,
    },
    {
      label: "Clips",
      value: String(clipCount),
      detail: "linked videos",
      icon: Video,
    },
  ];

  return (
    <div className="mt-5 grid gap-3 lg:grid-cols-[minmax(0,1.4fr)_minmax(17rem,0.6fr)]">
      <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-brand">
            {issue.status}
          </span>
          <span className="rounded-full bg-muted/45 px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
            Opened {issue.createdAt}
          </span>
          <span className="rounded-full bg-muted/45 px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
            {issue.scope}
          </span>
        </div>
        <h2 className="mt-4 text-sm font-bold">Case file summary</h2>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">
          This room gathers public evidence, affected-citizen signals, discussion,
          clips and help offers around one approved civic issue.
        </p>
        <div className="mt-4 grid gap-2">
          <CaseInfoRow label="Why now" value={issue.whyNow} />
          <CaseInfoRow
            label="Public interest"
            value={issue.publicInterestReason}
          />
          <CaseInfoRow
            label="Affected"
            value={caseListDisplay(issue.affectedGroups, issue.affectedScope)}
          />
          <CaseInfoRow
            label="Responsible"
            value={caseListDisplay(issue.responsibleParties)}
          />
          <CaseInfoRow
            label="First action"
            value={issue.firstPublicAction}
          />
          <CaseInfoRow
            label="Sources"
            value={caseListDisplay(issue.supportingLinks)}
          />
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {issue.needs.map((need) => (
            <span
              key={need}
              className="rounded-lg bg-background/65 px-2.5 py-1.5 text-xs font-bold text-foreground ring-1 ring-border/20 dark:ring-white/8"
            >
              {need}
            </span>
          ))}
        </div>
      </section>

      <section className="grid grid-cols-2 gap-2">
        {summaryItems.map((item) => (
          <CaseMetric key={item.label} {...item} />
        ))}
      </section>
    </div>
  );
}

function CaseInfoRow({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  if (!value) return null;

  return (
    <div className="grid gap-1 rounded-lg bg-background/55 p-3 ring-1 ring-border/20 dark:ring-white/8 sm:grid-cols-[8rem_1fr]">
      <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </p>
      <p className="break-words text-sm leading-6 text-foreground">{value}</p>
    </div>
  );
}

function caseListDisplay(
  values: string[] | null | undefined,
  fallback?: string | null,
) {
  const visibleValues = values?.filter(Boolean) ?? [];
  if (visibleValues.length > 0) return visibleValues.join(", ");
  return fallback ?? null;
}

function CaseMetric({
  label,
  value,
  detail,
  icon: MetricIcon,
}: {
  label: string;
  value: string;
  detail: string;
  icon: LucideIcon;
}) {
  return (
    <div className="rounded-xl bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex items-center justify-between gap-2">
        <p className="text-[11px] font-black uppercase tracking-[0.12em] text-muted-foreground">
          {label}
        </p>
        <MetricIcon className="size-4 text-brand" aria-hidden="true" />
      </div>
      <p className="mt-2 text-xl font-black tracking-normal">{value}</p>
      <p className="mt-0.5 text-[11px] font-semibold text-muted-foreground">
        {detail}
      </p>
    </div>
  );
}

function EvidenceFileMedia({
  file,
}: {
  file: NonNullable<ReturnType<typeof issueToRoom>["evidenceFiles"]>[number];
}) {
  if (!file.url) {
    return (
      <div className="flex aspect-video items-center justify-center rounded-lg bg-brand/10 text-brand ring-1 ring-brand/15">
        <FileText className="size-7" aria-hidden="true" />
      </div>
    );
  }

  if (file.type === "image") {
    return (
      <img
        src={file.url}
        alt={file.fileName}
        className="aspect-video w-full rounded-lg object-cover"
      />
    );
  }

  if (file.type === "video") {
    return (
      <video
        src={file.url}
        controls
        preload="metadata"
        className="aspect-video w-full rounded-lg bg-black"
      />
    );
  }

  if (file.type === "audio") {
    return (
      <div className="rounded-lg bg-background p-4 ring-1 ring-border/20 dark:ring-white/8">
        <audio src={file.url} controls className="w-full" />
      </div>
    );
  }

  if (file.contentType === "application/pdf") {
    return (
      <iframe
        src={file.url}
        title={file.fileName}
        className="h-64 w-full rounded-lg bg-background"
      />
    );
  }

  return (
    <div className="flex aspect-video flex-col items-center justify-center rounded-lg bg-brand/10 p-4 text-center text-brand ring-1 ring-brand/15">
      <FileText className="size-7" aria-hidden="true" />
      <p className="mt-2 text-xs font-bold text-foreground">Approved file</p>
    </div>
  );
}

function EvidenceBadge({ status }: { status: "Verified" | "Under review" | "Needs source" }) {
  if (status === "Verified") {
    return (
      <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black text-brand">
        <CheckCircle2 className="size-3" aria-hidden="true" />
        Verified
      </span>
    );
  }

  if (status === "Needs source") {
    return (
      <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-destructive/10 px-2.5 py-1 text-[11px] font-black text-destructive">
        <AlertTriangle className="size-3" aria-hidden="true" />
        Needs source
      </span>
    );
  }

  return (
    <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-muted/55 px-2.5 py-1 text-[11px] font-black text-muted-foreground">
      <FileText className="size-3" aria-hidden="true" />
      Under review
    </span>
  );
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function Panel({
  id,
  title,
  icon: Icon,
  children,
}: {
  id?: string;
  title: string;
  icon: LucideIcon;
  children: ReactNode;
}) {
  return (
    <section
      id={id}
      className="scroll-mt-28 rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
    >
      <h2 className="mb-4 flex items-center gap-2 text-sm font-bold">
        <Icon className="size-4 text-brand" aria-hidden="true" />
        {title}
      </h2>
      {children}
    </section>
  );
}
