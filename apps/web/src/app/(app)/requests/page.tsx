"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { IssuePinMap } from "@/components/app/issue-pin-map";
import { RoomCardSkeleton } from "@/components/app/loading-skeletons";
import { Button } from "@/components/ui/button";
import {
  listMyIssueRequests,
  type IssueRequest,
  type IssueRequestStatus,
} from "@/lib/crox-issue-requests";
import { listIssues, type Issue } from "@/lib/crox-issues";
import { cn } from "@/lib/utils";

const statusMeta = {
  submitted: {
    label: "Under review",
    icon: "material-symbols:hourglass-top-rounded",
    className: "bg-muted text-muted-foreground ring-border/25",
    next: "Waiting for moderator decision.",
  },
  approved: {
    label: "Approved",
    icon: "material-symbols:check-circle-rounded",
    className: "bg-brand/10 text-brand ring-brand/20",
    next: "Issue room is available when publishing finishes.",
  },
  rejected: {
    label: "Rejected",
    icon: "material-symbols:cancel-rounded",
    className: "bg-destructive/10 text-destructive ring-destructive/20",
    next: "Review the reason and submit a stronger request.",
  },
  duplicate_redirected: {
    label: "Redirected",
    icon: "material-symbols:call-merge-rounded",
    className: "bg-sky-500/10 text-sky-700 ring-sky-500/20 dark:text-sky-300",
    next: "A similar issue room already exists. Contribute there so attention stays focused.",
  },
} satisfies Record<
  IssueRequestStatus,
  { label: string; icon: string; className: string; next: string }
>;

export default function RequestsPage() {
  const { getToken } = useAuth();
  const [requests, setRequests] = useState<IssueRequest[]>([]);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function loadRequests({ showLoading = true }: { showLoading?: boolean } = {}) {
    if (showLoading) setIsLoading(true);
    setErrorMessage(null);

    try {
      const [myRequests, publishedIssues] = await Promise.all([
        listMyIssueRequests(getToken),
        listIssues(getToken),
      ]);
      setRequests(myRequests);
      setIssues(publishedIssues);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Could not load your requests.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadRequests({ showLoading: false });
    }, 0);

    return () => window.clearTimeout(timeoutId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const issueByRequestId = useMemo(() => {
    return new Map(
      issues
        .filter((issue) => issue.source_issue_request_id)
        .map((issue) => [issue.source_issue_request_id, issue]),
    );
  }, [issues]);

  const counts = useMemo(() => {
    return requests.reduce(
      (current, request) => {
        current[getRequestTrackerStatus(request, issueByRequestId.get(request.id))] += 1;
        return current;
      },
      {
        submitted: 0,
        approved: 0,
        rejected: 0,
        duplicate_redirected: 0,
      } satisfies Record<IssueRequestStatus, number>,
    );
  }, [issueByRequestId, requests]);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              My requests
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Track submitted issues.
            </h1>
          </div>
          <Button size="sm" className="bg-brand text-primary-foreground hover:bg-brand/90" asChild>
            <Link href="/request-issue">
              <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
              New request
            </Link>
          </Button>
        </div>
      </header>

      <section className="space-y-4 px-4 py-5 pb-24">
        <div className="grid gap-2 sm:grid-cols-3">
          <RequestCountCard label="Under review" value={counts.submitted} />
          <RequestCountCard label="Approved" value={counts.approved} />
          <RequestCountCard
            label="Redirected / rejected"
            value={counts.duplicate_redirected + counts.rejected}
          />
        </div>

        {errorMessage ? (
          <div className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
              <Button type="button" size="sm" variant="secondary" onClick={() => void loadRequests()}>
                Retry
              </Button>
            </div>
          </div>
        ) : null}

        {isLoading ? (
          <div className="space-y-1 overflow-hidden rounded-xl bg-background ring-1 ring-border/20 dark:ring-white/8">
            {Array.from({ length: 3 }).map((_, index) => (
              <RoomCardSkeleton key={index} />
            ))}
          </div>
        ) : null}

        {!isLoading && !errorMessage && requests.length === 0 ? (
          <div className="rounded-xl bg-muted/18 p-5 ring-1 ring-border/20 dark:ring-white/8">
            <div className="flex items-start gap-3">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:add-location-alt-rounded" className="size-4" aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-sm font-semibold">No issue requests yet.</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Start one with a title, place, map pin, and evidence note.
                </p>
                <Button size="sm" className="mt-4 bg-brand text-primary-foreground hover:bg-brand/90" asChild>
                  <Link href="/request-issue">Create request</Link>
                </Button>
              </div>
            </div>
          </div>
        ) : null}

        {!isLoading && requests.length > 0 ? (
          <div className="space-y-3">
            {requests.map((request) => (
              <RequestCard
                key={request.id}
                request={request}
                publishedIssue={issueByRequestId.get(request.id)}
              />
            ))}
          </div>
        ) : null}
      </section>
    </>
  );
}

function RequestCountCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-xl font-black">{value}</p>
      <p className="mt-1 text-xs font-semibold text-muted-foreground">{label}</p>
    </div>
  );
}

function RequestCard({
  request,
  publishedIssue,
}: {
  request: IssueRequest;
  publishedIssue?: Issue;
}) {
  const trackerStatus = getRequestTrackerStatus(request, publishedIssue);
  const meta = statusMeta[trackerStatus];
  const submittedAt = formatDate(request.created_at);
  const reviewedAt = request.reviewed_at ? formatDate(request.reviewed_at) : null;
  const latitude = request.latitude;
  const longitude = request.longitude;
  const hasCoordinates = latitude !== null && longitude !== null;

  return (
    <article className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={cn(
                "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-black ring-1",
                meta.className,
              )}
            >
              <Icon icon={meta.icon} className="size-3.5" aria-hidden="true" />
              {meta.label}
            </span>
            <span className="text-xs font-semibold text-muted-foreground">
              {request.topic} · {request.scope}
            </span>
            {request.pending_update_created_at ? (
              <span className="rounded-full bg-amber-500/10 px-2.5 py-1 text-[11px] font-black text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
                Pending edit
              </span>
            ) : null}
          </div>
          <h2 className="mt-3 text-base font-black leading-5">{request.title}</h2>
          <p className="mt-2 line-clamp-2 text-sm leading-6 text-muted-foreground">
            {request.description}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="secondary" asChild>
            <Link href={`/requests/${request.id}`}>
              View details
              <Icon icon="material-symbols:arrow-forward-rounded" className="size-4" aria-hidden="true" />
            </Link>
          </Button>
          {publishedIssue ? (
            <Button
              size="sm"
              variant="secondary"
              className="h-8 rounded-full border-brand/20 bg-brand/8 px-2.5 text-[11px] font-black text-brand hover:bg-brand hover:text-primary-foreground"
              asChild
            >
              <Link href={`/issues/${publishedIssue.slug}`}>
                Open room
                <Icon icon="material-symbols:arrow-forward-rounded" className="size-3" aria-hidden="true" />
              </Link>
            </Button>
          ) : null}
        </div>
      </div>

      <div className="mt-4 grid gap-2 text-xs font-semibold text-muted-foreground sm:grid-cols-2">
        <span className="inline-flex items-center gap-1.5">
          <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
          {request.location}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <Icon icon="material-symbols:schedule-rounded" className="size-3.5 text-brand" aria-hidden="true" />
          Submitted {submittedAt}
        </span>
        {hasCoordinates ? (
          <span className="inline-flex items-center gap-1.5">
            <Icon icon="material-symbols:my-location-rounded" className="size-3.5 text-brand" aria-hidden="true" />
            {latitude.toFixed(5)}, {longitude.toFixed(5)}
          </span>
        ) : null}
        {reviewedAt ? (
          <span className="inline-flex items-center gap-1.5">
            <Icon icon="material-symbols:fact-check-rounded" className="size-3.5 text-brand" aria-hidden="true" />
            Reviewed {reviewedAt}
          </span>
        ) : null}
      </div>

      {hasCoordinates ? (
        <div className="mt-4">
          <IssuePinMap
            latitude={latitude}
            longitude={longitude}
            label={`${request.title} map location`}
          />
        </div>
      ) : null}

      <div className="mt-4 rounded-lg bg-background/58 p-3 ring-1 ring-border/20 dark:ring-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
          Current step
        </p>
        <p className="mt-1 text-sm font-semibold">{publishedIssue ? "Issue room opened." : meta.next}</p>
        {request.duplicate_check_status === "possible_duplicate" ? (
          <p className="mt-2 flex items-start gap-2 rounded-lg bg-amber-500/10 p-2 text-sm leading-5 text-amber-700 dark:text-amber-300">
            <Icon icon="material-symbols:content-copy-outline-rounded" className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            A similar request may already exist. Moderators will compare it before deciding.
          </p>
        ) : null}
        {request.review_reason ? (
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Decision reason: {request.review_reason}
          </p>
        ) : null}
      </div>
    </article>
  );
}

function getRequestTrackerStatus(
  request: IssueRequest,
  publishedIssue?: Issue,
): IssueRequestStatus {
  if (request.status === "duplicate_redirected") return "duplicate_redirected";
  if (request.status === "rejected") return "rejected";
  if (request.status === "approved" || publishedIssue) return "approved";
  return "submitted";
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}
