import { notFound } from "next/navigation";
import {
  FileText,
  MapPin,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";

import { CroxAppShell } from "@/components/app/crox-app-shell";
import { ContentReportButton } from "@/components/app/content-report-button";
import { IssueRoomTabs } from "@/components/app/issue-room-tabs";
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
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                {issue.topic} · {issue.roomTypeLabel ?? "Room"}
              </p>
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

        <IssueRoomTabs
          issue={issue}
          publicIssue={publicIssue}
          videoUpdates={videoUpdates}
        />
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
