/* eslint-disable @next/next/no-img-element -- Public evidence images use short-lived signed storage URLs. */
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Filter,
  FileText,
  MapPin,
  MessageCircle,
  Reply,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { Icon } from "@iconify/react";
import Link from "next/link";

import { FeedComposer } from "@/components/app/feed-composer";
import { FeedNewsSection } from "@/components/app/feed-news-section";
import { IndiaIssueMap } from "@/components/app/india-issue-map";
import { IssueCard } from "@/components/app/issue-card";
import { Button } from "@/components/ui/button";
import { issueToRoom, listPublicIssues } from "@/lib/crox-issues";
import { listVideoUpdates } from "@/lib/crox-video-updates";

const tabs = ["For you", "Assam", "India-wide", "Evidence", "Live"];

export default async function FeedPage() {
  const approvedRooms = await listPublicIssues()
    .then((issues) => issues.map(issueToRoom))
    .catch(() => []);
  const evidencePosts = approvedRooms
    .flatMap((issue) =>
      (issue.evidenceFiles ?? []).map((file) => ({
        issue,
        file,
      })),
    )
    .slice(0, 4);
  const discussionItems = approvedRooms
    .flatMap((issue) =>
      (issue.comments ?? []).flatMap((comment) => [
        { issue, comment, parentAuthor: null as string | null },
        ...(comment.replies ?? []).map((reply) => ({
          issue,
          comment: reply,
          parentAuthor: comment.author,
        })),
      ]),
    )
    .slice(0, 6);
  const videoUpdates = await listVideoUpdates({ limit: 6 })
    .then((page) => page.items)
    .catch(() => []);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Civic feed</p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">Issue rooms only.</h1>
          </div>
          <div className="flex items-center gap-2">
            <Button size="sm" variant="ghost" aria-label="Search issues">
              <Search className="size-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
        <div className="mt-4 flex gap-1.5 overflow-x-auto rounded-2xl bg-muted/20 p-1 ring-1 ring-border/20 dark:ring-white/8">
          {tabs.map((tab, index) => (
            <button
              key={tab}
              className={
                index === 0
                  ? "shrink-0 rounded-xl bg-brand px-3.5 py-2 text-[11px] font-black text-primary-foreground shadow-sm shadow-brand/15"
                  : "shrink-0 rounded-xl px-3.5 py-2 text-[11px] font-bold text-muted-foreground transition hover:bg-background/70 hover:text-foreground"
              }
            >
              {tab}
            </button>
          ))}
        </div>
      </header>

      <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Icon icon="material-symbols:movie-rounded" className="size-4 text-brand" aria-hidden="true" />
            Clips
          </div>
          <Link
            href="/creels"
            className="text-xs font-bold text-muted-foreground transition hover:text-brand"
          >
            View all
          </Link>
        </div>

        {videoUpdates.length === 0 ? (
          <div className="rounded-xl bg-muted/15 px-4 py-3 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            Issue-linked videos appear here after users publish them.
          </div>
        ) : (
          <div className="-mx-4 flex gap-3 overflow-x-auto px-4 pb-1">
            {videoUpdates.map((update) => (
              <article
                key={`video-reel-${update.id}`}
                className="group w-40 shrink-0 overflow-hidden rounded-2xl bg-black shadow-lg shadow-black/15 ring-1 ring-white/10 transition hover:-translate-y-0.5 hover:ring-brand/35"
              >
                <div className="relative aspect-[9/16] bg-muted/30">
                  {update.video_url ? (
                    <video
                      src={update.video_url}
                      controls
                      muted
                      playsInline
                      preload="metadata"
                      className="h-full w-full bg-black object-cover transition duration-500 group-hover:scale-[1.03]"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center px-4 text-center text-xs font-semibold text-white/70">
                      Video unavailable
                    </div>
                  )}

                  <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black via-black/25 to-black/10" />

                  <div className="pointer-events-none absolute left-2.5 top-2.5 rounded-full bg-black/45 px-2 py-1 text-[9px] font-black uppercase tracking-[0.12em] text-white backdrop-blur">
                    {update.issue_topic}
                  </div>

                  <span className="pointer-events-none absolute right-2.5 top-2.5 flex size-8 items-center justify-center rounded-full bg-white/18 text-white shadow-lg shadow-black/20 backdrop-blur transition group-hover:bg-brand">
                    <Icon icon="material-symbols:play-arrow-rounded" className="size-5" aria-hidden="true" />
                  </span>

                  <div className="pointer-events-none absolute inset-x-0 bottom-0 p-3 text-white">
                    <h2 className="line-clamp-2 text-sm font-black leading-4">
                      {update.title}
                    </h2>
                    <p className="mt-1 line-clamp-1 text-[11px] font-semibold text-white/70">
                      {update.issue_location}
                    </p>
                    <Link
                      href={`/issues/${update.issue_slug}`}
                      className="pointer-events-auto mt-2 inline-flex h-7 items-center gap-1.5 rounded-full bg-brand px-2.5 text-[11px] font-black text-primary-foreground transition hover:bg-brand/90"
                    >
                      <Icon icon="material-symbols:forum-rounded" className="size-3.5" aria-hidden="true" />
                      Open
                    </Link>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <FeedComposer />

      <FeedNewsSection />

      <section className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <FileText className="size-4 text-brand" aria-hidden="true" />
            Evidence feed
          </div>
          <Link
            href="/feed#evidence"
            className="text-xs font-bold text-muted-foreground transition hover:text-brand"
          >
            View all
          </Link>
        </div>

        <div id="evidence" className="grid gap-3">
          {evidencePosts.length === 0 ? (
            <EmptyFeedState
              title="No evidence has been published yet."
              body="Approved evidence will appear here after moderators review submitted issue requests."
              href="/request-issue"
              action="Request an issue room"
            />
          ) : null}

          {evidencePosts.map(({ issue, file }) => (
            <article
              key={`evidence-${file.id}`}
              className="group overflow-hidden rounded-2xl bg-muted/20 ring-1 ring-border/20 transition hover:bg-muted/30 dark:ring-white/8"
            >
              <Link href={`/issues/${issue.slug}#evidence`} className="block">
                {file.type === "image" && file.url ? (
                  <img
                    src={file.url}
                    alt={file.fileName}
                    className="aspect-[16/9] w-full object-cover transition duration-500 group-hover:scale-[1.01]"
                  />
                ) : (
                  <div className="flex aspect-[16/9] w-full items-center justify-center bg-brand/10 text-brand">
                    <FileText className="size-7" aria-hidden="true" />
                  </div>
                )}
              </Link>
              <div className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-black uppercase tracking-[0.12em] text-brand">
                        {file.type}
                      </span>
                      <PostEvidenceBadge status="Verified" />
                    </div>
                    <p className="mt-3 text-[11px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                      Linked room
                    </p>
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    className="h-8 shrink-0 rounded-full border-transparent bg-transparent px-2.5 text-[11px] font-black text-brand shadow-none hover:bg-brand/10 hover:text-brand"
                    asChild
                  >
                    <Link href={`/issues/${issue.slug}`}>
                      Open room
                      <ArrowRight className="size-3" aria-hidden="true" />
                    </Link>
                  </Button>
                </div>

                <Link href={`/issues/${issue.slug}`} className="mt-1 block">
                  <h2 className="font-serif text-lg font-semibold leading-tight tracking-normal transition hover:text-brand">
                    {issue.title}
                  </h2>
                </Link>
                <p className="mt-1 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
                  <MapPin className="size-3.5" aria-hidden="true" />
                  {issue.scope} · {issue.location}
                </p>
                <p className="mt-2 text-sm font-semibold text-muted-foreground">
                  {file.fileName}
                </p>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  {file.contentType} · {file.createdAt}
                </p>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                  <Link
                    href={`/issues/${issue.slug}#evidence`}
                    className="inline-flex items-center gap-1.5 text-xs font-black text-brand transition hover:text-foreground"
                  >
                    View evidence
                    <ArrowRight className="size-3.5" aria-hidden="true" />
                  </Link>
                  <span className="text-xs font-semibold text-muted-foreground">
                    Under {issue.title}
                  </span>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <MessageCircle className="size-4 text-brand" aria-hidden="true" />
            Discussion stream
          </div>
          <span className="text-xs font-bold text-muted-foreground">
            Room-linked only
          </span>
        </div>

        <div id="discussion" className="space-y-3">
          {discussionItems.length === 0 ? (
            <EmptyFeedState
              title="No room discussions yet."
              body="Discussion will open once real issue rooms have been approved."
            />
          ) : null}

          {discussionItems.map(({ issue, comment, parentAuthor }) => (
            <article
              key={`discussion-${comment.id}`}
              className="rounded-3xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
            >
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
                    <PostEvidenceBadge status={comment.status} />
                  </div>
                  {parentAuthor ? (
                    <p className="mt-2 inline-flex items-center gap-1 rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                      <Reply className="size-3" aria-hidden="true" />
                      Replying to {parentAuthor}
                    </p>
                  ) : null}
                  <p className="mt-2 text-sm leading-6 text-foreground">{comment.body}</p>
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                    <Link
                      href={`/issues/${issue.slug}#discussion`}
                      className="text-xs font-bold text-muted-foreground transition hover:text-brand"
                    >
                      Issue: {issue.title}
                    </Link>
                    <span className="text-xs font-bold text-brand">
                      {comment.support} support
                    </span>
                  </div>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Sparkles className="size-4 text-brand" aria-hidden="true" />
            Priority rooms
          </div>
          <button className="inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-bold text-muted-foreground hover:bg-muted/45 hover:text-foreground">
            <Filter className="size-3.5" aria-hidden="true" />
            District wise
          </button>
        </div>
      </section>

      {approvedRooms.map((issue) => (
        <IssueCard key={issue.slug} issue={issue} />
      ))}

      {approvedRooms.length === 0 ? (
        <section className="border-b border-border/35 bg-background px-4 py-8 dark:border-white/8">
          <EmptyFeedState
            title="No public issue rooms yet."
            body="Submitted requests will appear as public rooms after duplicate checks and moderation."
            href="/request-issue"
            action="Start a request"
          />
        </section>
      ) : null}

      <section className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="mb-4 flex items-center gap-2 text-sm font-bold">
          <ShieldCheck className="size-4 text-brand" aria-hidden="true" />
          Verified updates
        </div>
        <div className="space-y-4">
            <EmptyFeedState
              title="No verified updates yet."
              body="Updates will appear here when approved rooms receive moderated activity."
            />
        </div>
      </section>

      <div className="px-4 py-5 pb-24 xl:hidden">
        <IndiaIssueMap />
      </div>
    </>
  );
}

function EmptyFeedState({
  title,
  body,
  href,
  action,
}: {
  title: string;
  body: string;
  href?: string;
  action?: string;
}) {
  return (
    <div className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-sm font-bold">{title}</p>
      <p className="mt-1 text-xs leading-5 text-muted-foreground">{body}</p>
      {href && action ? (
        <Link
          href={href}
          className="mt-3 inline-flex items-center gap-1.5 text-xs font-black text-brand transition hover:text-foreground"
        >
          {action}
          <ArrowRight className="size-3.5" aria-hidden="true" />
        </Link>
      ) : null}
    </div>
  );
}

function PostEvidenceBadge({
  status,
}: {
  status: "Verified" | "Under review" | "Needs source";
}) {
  if (status === "Verified") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-brand/10 px-2 py-0.5 font-semibold text-brand">
        <CheckCircle2 className="size-3" aria-hidden="true" />
        Verified
      </span>
    );
  }

  if (status === "Needs source") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-destructive/10 px-2 py-0.5 font-semibold text-destructive">
        <AlertTriangle className="size-3" aria-hidden="true" />
        Needs source
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-muted/55 px-2 py-0.5 font-semibold text-muted-foreground">
      <FileText className="size-3" aria-hidden="true" />
      Under review
    </span>
  );
}
