import {
  ArrowRight,
  BadgeCheck,
  CalendarClock,
  CheckCircle2,
  FileSearch,
  MapPin,
  Scale,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { IssueActionBar } from "@/components/app/issue-action-bar";
import { Button } from "@/components/ui/button";
import type { IssueRoom } from "@/lib/crox-data";
import { topicIcons } from "@/lib/crox-data";

export function IssueCard({ issue, compact = false }: { issue: IssueRoom; compact?: boolean }) {
  const Icon = topicIcons[issue.topic] ?? BadgeCheck;
  const verifiedCount =
    issue.evidenceItems?.filter((item) => item.status === "Verified").length ?? 0;
  const reviewCount =
    issue.evidenceItems?.filter((item) => item.status !== "Verified").length ?? 0;
  const hasContext =
    issue.evidenceItems?.length || issue.legalUpdate || issue.expertUpdate || issue.meeting;

  return (
    <article className="group border-b border-border/35 bg-background px-4 py-5 transition hover:bg-muted/20 dark:border-white/8">
      <div className="flex gap-3">
        <div className="flex size-10 shrink-0 items-center justify-center rounded-full bg-brand/12 text-brand ring-1 ring-brand/20">
          <Icon className="size-4" aria-hidden="true" />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
            <Link
              href={`/profiles/${issue.createdByHandle}`}
              className="font-bold text-foreground transition hover:text-brand"
            >
              {issue.createdBy}
            </Link>
            <span>{issue.creatorRole}</span>
            <span>·</span>
            <span>{issue.createdAt}</span>
            <span className="rounded-full bg-brand/10 px-2 py-0.5 font-semibold text-brand">
              {issue.status}
            </span>
          </div>

          <Link href={`/issues/${issue.slug}`} className="mt-2 block">
            <h2 className="font-serif text-[1.35rem] font-semibold leading-tight tracking-normal group-hover:text-brand sm:text-[1.55rem]">
              {issue.title}
            </h2>
          </Link>

          <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden="true" />
            {issue.scope} · {issue.location}
          </p>

          <p className="mt-3 text-sm leading-6 text-muted-foreground">{issue.summary}</p>

          {hasContext ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {verifiedCount ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-bold text-brand">
                  <CheckCircle2 className="size-3" aria-hidden="true" />
                  {verifiedCount} verified
                </span>
              ) : null}
              {reviewCount ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-muted/45 px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  <FileSearch className="size-3" aria-hidden="true" />
                  {reviewCount} review
                </span>
              ) : null}
              {issue.legalUpdate ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-muted/45 px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  <Scale className="size-3" aria-hidden="true" />
                  lawyer note
                </span>
              ) : null}
              {issue.meeting ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-muted/45 px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  <CalendarClock className="size-3" aria-hidden="true" />
                  {issue.meeting.status.toLowerCase()}
                </span>
              ) : null}
            </div>
          ) : null}

          {!compact && issue.image ? (
            <Link
              href={`/issues/${issue.slug}`}
              className="mt-4 block overflow-hidden rounded-2xl border border-border/35 bg-muted/25 dark:border-white/8"
            >
              <Image
                src={issue.image}
                alt=""
                width={900}
                height={460}
                className="aspect-[16/8] w-full object-cover transition duration-500 group-hover:scale-[1.015]"
                priority={issue.slug === "assam-flood-response"}
              />
            </Link>
          ) : null}

          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <IssueActionBar metrics={issue} />
            <Button size="sm" variant="secondary" asChild>
              <Link href={`/issues/${issue.slug}`}>
                Open room
                <ArrowRight className="size-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </article>
  );
}
