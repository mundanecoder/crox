import { notFound } from "next/navigation";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  FileText,
  Gavel,
  Heart,
  MapPin,
  MessageCircle,
  Radio,
  Reply,
  Scale,
  ShieldCheck,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

import { IndiaIssueMap } from "@/components/app/india-issue-map";
import { IssueActionBar } from "@/components/app/issue-action-bar";
import { Button } from "@/components/ui/button";
import type { IssueComment } from "@/lib/crox-data";
import { getIssueRoom, issueRooms } from "@/lib/crox-data";

export function generateStaticParams() {
  return issueRooms.map((issue) => ({ slug: issue.slug }));
}

export default async function IssueRoomPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const issue = getIssueRoom(slug);

  if (!issue) notFound();

  return (
    <>
      <article>
        <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">{issue.topic} issue room</p>
          <h1 className="mt-1 font-serif text-2xl font-semibold">{issue.title}</h1>
          <p className="mt-2 flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden="true" />
            {issue.scope} · {issue.location} · {issue.coordinates}
          </p>
          <p className="mt-2 text-xs font-semibold text-muted-foreground">
            Created by{" "}
            <Link
              href={`/profiles/${issue.createdByHandle}`}
              className="text-foreground transition hover:text-brand"
            >
              {issue.createdBy}
            </Link>{" "}
            · {issue.creatorRole}
          </p>
        </header>

        <section id="evidence" className="scroll-mt-20 border-b border-border/35 px-4 py-5 dark:border-white/8">
          {issue.image ? (
            <div className="mb-5 overflow-hidden rounded-3xl border border-border/35 bg-muted/20 dark:border-white/8">
              <Image
                src={issue.image}
                alt=""
                width={900}
                height={460}
                className="aspect-[16/8] w-full object-cover"
                priority
              />
            </div>
          ) : null}

          <p className="text-sm leading-6 text-muted-foreground">{issue.summary}</p>

          <div className="mt-4">
            <IssueActionBar metrics={issue} />
          </div>

          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <Button className="bg-brand text-primary-foreground hover:bg-brand/90">
              <Users className="size-4" aria-hidden="true" />
              I am affected
            </Button>
            <Button variant="secondary">
              <FileText className="size-4" aria-hidden="true" />
              Add evidence
            </Button>
            <Button variant="secondary">
              <Radio className="size-4" aria-hidden="true" />
              Join discussion
            </Button>
          </div>
        </section>

        <section className="grid gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-2 dark:border-white/8">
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

          <Panel title="Help needed" icon={Scale}>
            <div className="flex flex-wrap gap-2">
              {issue.needs.map((item) => (
                <span key={item} className="rounded-full bg-brand/10 px-3 py-2 text-xs font-bold text-brand">
                  {item}
                </span>
              ))}
            </div>
          </Panel>

          <Panel title="Upcoming action" icon={CalendarClock}>
            {issue.meeting ? (
              <div className="rounded-2xl bg-background/64 p-4 ring-1 ring-border/20 dark:ring-white/8">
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

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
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
            {(issue.evidenceItems ?? [
              {
                label: "Initial evidence",
                detail: "Moderators have not published the detailed evidence ledger yet.",
                status: "Under review" as const,
              },
            ]).map((item) => (
              <div
                key={`${item.label}-${item.status}`}
                className="flex items-start justify-between gap-4 rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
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

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
          <h2 className="mb-4 text-sm font-bold">Expert and lawyer updates</h2>
          <div className="grid gap-3 md:grid-cols-2">
            {issue.legalUpdate ? (
              <div className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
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
                  <div key={expert} className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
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
          <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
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

        <section id="discussion" className="scroll-mt-20 border-b border-border/35 px-4 py-5 dark:border-white/8">
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                Discussion
              </p>
              <h2 className="mt-1 text-base font-bold">Comments tied to this issue room.</h2>
            </div>
            <MessageCircle className="size-5 text-brand" aria-hidden="true" />
          </div>

          <div className="mb-4 rounded-3xl bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <div className="flex gap-3">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-2xl bg-brand text-xs font-black text-primary-foreground">
                C
              </span>
              <div className="min-w-0 flex-1">
                <button className="min-h-11 w-full rounded-2xl bg-background/70 px-4 text-left text-sm font-medium text-muted-foreground ring-1 ring-border/20 transition hover:bg-background dark:ring-white/8">
                  Add a useful comment, question, or update for moderators
                </button>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-[11px] font-semibold text-muted-foreground">
                    Comments may be hidden if they are unrelated, abusive, or unsupported claims.
                  </p>
                  <Button size="sm" className="h-8 bg-brand px-3 text-[11px] text-primary-foreground hover:bg-brand/90">
                    Comment
                  </Button>
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {(issue.comments ?? [
              {
                id: "empty-comment",
                author: "Moderator queue",
                authorHandle: "student-rights-desk",
                role: "Moderator verified desk",
                time: "Now",
                status: "Under review" as const,
                body:
                  "Discussion has not started yet. Add facts, questions, or official references connected to this issue.",
                support: 0,
              },
            ]).map((comment) => (
              <ThreadedComment key={comment.id} comment={comment} />
            ))}
          </div>
        </section>

        <div className="px-4 py-5 pb-24">
          <IndiaIssueMap focusSlug={issue.slug} />
        </div>
      </article>
    </>
  );
}

function ThreadedComment({ comment, nested = false }: { comment: IssueComment; nested?: boolean }) {
  return (
    <div className={nested ? "ml-8 border-l border-border/25 pl-3 dark:border-white/8" : ""}>
      <article className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
        <div className="flex items-start gap-3">
          <Link
            href={`/profiles/${comment.authorHandle}`}
            className="flex size-9 shrink-0 items-center justify-center rounded-2xl bg-brand/10 text-xs font-black text-brand ring-1 ring-brand/15"
          >
            {comment.author
              .split(" ")
              .map((part) => part[0])
              .join("")
              .slice(0, 2)
              .toUpperCase()}
          </Link>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
              <Link
                href={`/profiles/${comment.authorHandle}`}
                className="font-bold text-foreground transition hover:text-brand"
              >
                {comment.author}
              </Link>
              <span>{comment.role}</span>
              <span>·</span>
              <span>{comment.time}</span>
              <EvidenceBadge status={comment.status} />
            </div>
            <p className="mt-2 text-sm leading-6 text-foreground">{comment.body}</p>
            {comment.evidenceRef ? (
              <p className="mt-2 inline-flex rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                Evidence: {comment.evidenceRef}
              </p>
            ) : null}
            <div className="mt-3 flex items-center gap-4 text-xs font-bold text-muted-foreground">
              <button className="inline-flex items-center gap-1.5 transition hover:text-brand">
                <Heart className="size-3.5" aria-hidden="true" />
                {comment.support} support
              </button>
              <button className="inline-flex items-center gap-1.5 transition hover:text-brand">
                <Reply className="size-3.5" aria-hidden="true" />
                Reply
              </button>
            </div>
          </div>
        </div>
      </article>

      {comment.replies?.length ? (
        <div className="mt-3 space-y-3">
          {comment.replies.map((reply) => (
            <ThreadedComment key={reply.id} comment={reply} nested />
          ))}
        </div>
      ) : null}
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

function Panel({
  title,
  icon: Icon,
  children,
}: {
  title: string;
  icon: LucideIcon;
  children: ReactNode;
}) {
  return (
    <section className="rounded-3xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <h2 className="mb-4 flex items-center gap-2 text-sm font-bold">
        <Icon className="size-4 text-brand" aria-hidden="true" />
        {title}
      </h2>
      {children}
    </section>
  );
}
