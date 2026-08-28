import {
  AlertTriangle,
  ArrowRight,
  Bell,
  CheckCircle2,
  Filter,
  FileText,
  MessageCircle,
  Reply,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { FeedComposer } from "@/components/app/feed-composer";
import { IndiaIssueMap } from "@/components/app/india-issue-map";
import { IssueActionBar } from "@/components/app/issue-action-bar";
import { IssueCard } from "@/components/app/issue-card";
import { Button } from "@/components/ui/button";
import { civicPosts, getIssueRoom, issueRooms } from "@/lib/crox-data";

const tabs = ["For you", "Assam", "India-wide", "Evidence", "Live"];
const evidencePosts = civicPosts.filter((post) => post.evidenceAttachment);
const discussionItems = issueRooms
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

export default function FeedPage() {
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
            <Button size="sm" variant="ghost" aria-label="Notifications">
              <Bell className="size-4" aria-hidden="true" />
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

      <FeedComposer />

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
          {evidencePosts.slice(0, 4).map((post) => {
            const issue = getIssueRoom(post.issueSlug);
            if (!issue || !post.evidenceAttachment) return null;

            return (
              <Link
                key={`evidence-${post.id}`}
                href={`/issues/${issue.slug}#evidence`}
                className="grid gap-3 rounded-3xl bg-muted/20 p-3 ring-1 ring-border/20 transition hover:bg-muted/30 sm:grid-cols-[9rem_1fr] dark:ring-white/8"
              >
                {post.evidenceAttachment.image ? (
                  <Image
                    src={post.evidenceAttachment.image}
                    alt=""
                    width={280}
                    height={180}
                    className="aspect-[16/10] w-full rounded-2xl object-cover"
                  />
                ) : (
                  <div className="flex aspect-[16/10] w-full items-center justify-center rounded-2xl bg-brand/10 text-brand">
                    <FileText className="size-5" aria-hidden="true" />
                  </div>
                )}
                <div className="min-w-0 self-center">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-black uppercase tracking-[0.12em] text-brand">
                      {post.evidenceAttachment.type}
                    </span>
                    {post.evidenceStatus ? <PostEvidenceBadge status={post.evidenceStatus} /> : null}
                  </div>
                  <h2 className="mt-2 text-sm font-black leading-5">
                    {post.evidenceAttachment.title}
                  </h2>
                  <p className="mt-1 text-xs font-semibold text-muted-foreground">
                    Issue: {issue.title}
                  </p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    {post.evidenceAttachment.source}
                  </p>
                  <span className="mt-3 inline-flex items-center gap-1.5 text-xs font-black text-brand">
                    View evidence
                    <ArrowRight className="size-3.5" aria-hidden="true" />
                  </span>
                </div>
              </Link>
            );
          })}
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

      {issueRooms.map((issue) => (
        <IssueCard key={issue.slug} issue={issue} />
      ))}

      <section className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="mb-4 flex items-center gap-2 text-sm font-bold">
          <ShieldCheck className="size-4 text-brand" aria-hidden="true" />
          Verified updates
        </div>
        <div className="space-y-4">
          {civicPosts.map((post) => {
            const issue = getIssueRoom(post.issueSlug);

            return (
              <article key={post.id} className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
                <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                  <Link
                    href={`/profiles/${post.authorHandle}`}
                    className="font-bold text-foreground transition hover:text-brand"
                  >
                    {post.author}
                  </Link>
                  <span>{post.role}</span>
                  <span>·</span>
                  <span>{post.time}</span>
                  <span className="rounded-full bg-brand/10 px-2 py-0.5 font-semibold text-brand">
                    {post.kind}
                  </span>
                  {post.evidenceStatus ? <PostEvidenceBadge status={post.evidenceStatus} /> : null}
                </div>
                <p className="mt-3 text-sm leading-6 text-foreground">{post.body}</p>
                {issue ? (
                  <div className="mt-3 rounded-2xl bg-background/64 p-3 ring-1 ring-border/20 dark:ring-white/8">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-brand">
                          Connected issue
                        </p>
                        <Link
                          href={`/issues/${issue.slug}`}
                          className="mt-1 block text-sm font-bold leading-5 transition hover:text-brand"
                        >
                          {issue.title}
                        </Link>
                        <p className="mt-1 text-xs font-semibold text-muted-foreground">
                          {issue.scope} · {issue.location}
                        </p>
                      </div>
                      <span className="shrink-0 rounded-full bg-muted/55 px-2 py-1 text-[10px] font-black text-muted-foreground">
                        {issue.topic}
                      </span>
                    </div>

                    {post.evidenceAttachment ? (
                      <Link
                        href={`/issues/${issue.slug}#evidence`}
                        className="mt-3 grid gap-3 rounded-2xl bg-muted/20 p-2 ring-1 ring-border/20 transition hover:bg-muted/35 sm:grid-cols-[8.5rem_1fr] dark:ring-white/8"
                      >
                        {post.evidenceAttachment.image ? (
                          <Image
                            src={post.evidenceAttachment.image}
                            alt=""
                            width={260}
                            height={160}
                            className="aspect-[16/10] w-full rounded-xl object-cover"
                          />
                        ) : (
                          <div className="flex aspect-[16/10] w-full items-center justify-center rounded-xl bg-brand/10 text-brand">
                            <FileText className="size-5" aria-hidden="true" />
                          </div>
                        )}
                        <div className="min-w-0 self-center">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-black uppercase tracking-[0.12em] text-brand">
                              {post.evidenceAttachment.type}
                            </span>
                            {post.evidenceStatus ? (
                              <PostEvidenceBadge status={post.evidenceStatus} />
                            ) : null}
                          </div>
                          <p className="mt-2 text-sm font-bold leading-5">
                            {post.evidenceAttachment.title}
                          </p>
                          <p className="mt-1 text-xs leading-5 text-muted-foreground">
                            {post.evidenceAttachment.source}
                          </p>
                        </div>
                      </Link>
                    ) : null}
                  </div>
                ) : null}
                <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <IssueActionBar metrics={post.metrics} />
                  {issue && post.evidenceAttachment ? (
                    <Link
                      href={`/issues/${issue.slug}#evidence`}
                      className="inline-flex items-center gap-1.5 text-xs font-black text-brand transition hover:text-foreground"
                    >
                      View evidence
                      <ArrowRight className="size-3.5" aria-hidden="true" />
                    </Link>
                  ) : null}
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <div className="px-4 py-5 pb-24 xl:hidden">
        <IndiaIssueMap />
      </div>
    </>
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
