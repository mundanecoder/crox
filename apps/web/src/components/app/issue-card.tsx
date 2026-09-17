import {
  ArrowRight,
  BadgeCheck,
  MapPin,
} from "lucide-react";
import { Icon } from "@iconify/react";
import Link from "next/link";

import { ContentReportButton } from "@/components/app/content-report-button";
import { FeedIssueActions } from "@/components/app/feed-issue-actions";
import { IssueAttachmentCarousel } from "@/components/app/issue-attachment-carousel";
import { IssueDiscussionThread } from "@/components/app/issue-discussion-thread";
import { IssueHelpPanel } from "@/components/app/issue-help-panel";
import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import type { IssueRoom } from "@/lib/crox-data";
import { topicIcons } from "@/lib/crox-data";
import { urgencyLabel } from "@/lib/issue-brief";

export function IssueCard({ issue, compact = false }: { issue: IssueRoom; compact?: boolean }) {
  const TopicIcon = topicIcons[issue.topic] ?? BadgeCheck;
  const comments = issue.comments ?? [];

  return (
    <article className="group border-t border-border/35 bg-background px-4 py-5 transition hover:bg-muted/10 dark:border-white/8 sm:px-6">
      <div className="flex items-start gap-3">
        <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground ring-1 ring-border/25 dark:ring-white/8">
          {issue.creatorProfileIsPublic && issue.createdByAvatarUrl ? (
            <UserAvatar
              imageUrl={issue.createdByAvatarUrl}
              name={issue.createdBy}
              size="md"
              className="rounded-full"
            />
          ) : (
            <TopicIcon className="size-4" aria-hidden="true" />
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              {issue.creatorProfileIsPublic ? (
                <Link
                  href={`/profiles/${issue.createdByHandle}`}
                  className="block truncate text-sm font-bold text-foreground transition hover:text-brand"
                >
                  {issue.createdBy}
                </Link>
              ) : (
                <span className="block truncate text-sm font-bold text-foreground">
                  {issue.createdBy}
                </span>
              )}
              <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
                {issue.creatorRole} · {issue.createdAt}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {issue.urgencyLevel ? (
                <span className="hidden items-center gap-1.5 rounded-md bg-destructive/10 px-2 py-1 text-[11px] font-semibold text-destructive sm:inline-flex">
                  <Icon icon="material-symbols:emergency-home-rounded" className="size-3.5" aria-hidden="true" />
                  {urgencyLabel(issue.urgencyLevel)}
                </span>
              ) : null}
              <span className="hidden items-center gap-1.5 rounded-md bg-brand/8 px-2 py-1 text-[11px] font-semibold text-brand sm:inline-flex">
                <span className="size-1.5 rounded-full bg-brand" aria-hidden="true" />
                {issue.status}
              </span>
              <Button
                size="sm"
                variant="secondary"
                className="h-8 rounded-full border-transparent bg-transparent px-2.5 text-[11px] font-black text-brand shadow-none hover:bg-brand/10 hover:text-brand"
                asChild
              >
                <Link href={`/issues/${issue.slug}`}>
                  Open room
                  <ArrowRight className="size-3" aria-hidden="true" />
                </Link>
              </Button>
              <Button
                size="sm"
                variant="secondary"
                className="h-8 rounded-full border-transparent bg-muted/50 px-2.5 text-[11px] font-black text-foreground shadow-none hover:bg-brand/10 hover:text-brand"
                asChild
              >
                <Link href={`/video-updates?issue=${issue.slug}`}>
                  <Icon icon="material-symbols:add-rounded" className="size-3.5" aria-hidden="true" />
                  <span className="hidden sm:inline">Create content</span>
                  <span className="sm:hidden">Create</span>
                </Link>
              </Button>
              <ContentReportButton compact targetId={issue.slug} targetType="issue" />
            </div>
          </div>

          <Link href={`/issues/${issue.slug}`} className="mt-4 block">
            <h2 className="font-serif text-[1.35rem] font-semibold leading-tight tracking-normal group-hover:text-brand sm:text-[1.55rem]">
              {issue.title}
            </h2>
          </Link>

          <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden="true" />
            {issue.scope} · {issue.location}
          </p>

          {issue.roomTypeLabel || issue.roomIntentLabel || issue.issueTypeLabel ? (
            <div className="mt-2 flex flex-wrap gap-2 text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
              {issue.roomTypeLabel ? (
                <span className="rounded-full bg-brand/10 px-2 py-1 text-brand">
                  {issue.roomTypeLabel}
                </span>
              ) : null}
              {issue.roomIntentLabel ? (
                <span className="rounded-full bg-muted/50 px-2 py-1">
                  {issue.roomIntentLabel}
                </span>
              ) : null}
              <span className="rounded-full bg-muted/50 px-2 py-1">
                {issue.issueTypeLabel}
              </span>
            </div>
          ) : null}

          <p className="mt-3 text-sm leading-6 text-muted-foreground">{issue.summary}</p>

          {!compact ? (
            <IssueAttachmentCarousel
              files={issue.evidenceFiles}
              fallbackImage={issue.image}
              issueSlug={issue.slug}
              title={issue.title}
            />
          ) : null}

          <div className="mt-4">
            <FeedIssueActions
              slug={issue.slug}
              watcherCount={issue.watcherCount}
              affectedCount={issue.affectedCount}
              evidenceCount={issue.evidence}
              discussionCount={issue.discussion}
              challengeCount={issue.challenge}
            />
          </div>

          <IssueHelpPanel
            slug={issue.slug}
            helpTypes={issue.helpNeeded}
            assignments={issue.helpAssignments}
            compact
          />

          {comments.length ? (
            <div className="mt-4">
              <p className="mb-1.5 text-[11px] font-black uppercase tracking-[0.12em] text-muted-foreground">
                Latest discussion
              </p>
              <IssueDiscussionThread
                comments={comments}
                slug={issue.slug}
                compact
                previewLimit={2}
                showEmpty={false}
              />
            </div>
          ) : null}
        </div>
      </div>
    </article>
  );
}
