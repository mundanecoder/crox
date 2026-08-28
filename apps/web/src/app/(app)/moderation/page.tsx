"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  assignIssueRequestReviewer,
  listIssueRequestReviewers,
  listIssueRequestReviewQueue,
  reviewIssueRequest,
  type AssignedToFilter,
  type DuplicateCheckStatus,
  type IssueRequest,
  type IssueRequestReviewer,
} from "@/lib/crox-issue-requests";
import { can } from "@/lib/crox-permissions";

const issueTopics = [
  "Floods",
  "Education",
  "Health",
  "Water",
  "Exams",
  "Governance",
  "Roads",
];

const issueScopes = ["Locality", "District", "State", "India-wide"];

const ageFilters = [
  { value: "all", label: "All ages", days: null },
  { value: "today", label: "Today", days: 1 },
  { value: "7d", label: "Last 7 days", days: 7 },
  { value: "30d", label: "Last 30 days", days: 30 },
] as const;

type AgeFilter = (typeof ageFilters)[number]["value"];

export default function ModerationPage() {
  const { getToken } = useAuth();
  const { user, isLoading: isUserLoading } = useCurrentCroxUser();
  const [requestPage, setRequestPage] = useState({
    items: [] as IssueRequest[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [selectedRequestId, setSelectedRequestId] = useState<string | null>(null);
  const [queueSearch, setQueueSearch] = useState("");
  const [duplicateFilter, setDuplicateFilter] = useState<
    "all" | DuplicateCheckStatus
  >("all");
  const [assignmentFilter, setAssignmentFilter] =
    useState<AssignedToFilter>("all");
  const [reviewers, setReviewers] = useState<IssueRequestReviewer[]>([]);
  const [reviewReasons, setReviewReasons] = useState<Record<string, string>>({});
  const [isLoadingQueue, setIsLoadingQueue] = useState(false);
  const [isLoadingReviewers, setIsLoadingReviewers] = useState(false);
  const [actionId, setActionId] = useState<string | null>(null);
  const [assignmentActionId, setAssignmentActionId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const canReview = can(user, "issue_request:review_issue_request");
  const canAssign = can(user, "issue_request:assign_reviewer");
  const requests = requestPage.items;
  const reviewerById = useMemo(() => {
    return new Map(reviewers.map((reviewer) => [reviewer.id, reviewer]));
  }, [reviewers]);
  const selectedRequest = useMemo(() => {
    return (
      requests.find((request) => request.id === selectedRequestId) ??
      requests[0] ??
      null
    );
  }, [requests, selectedRequestId]);
  const pageStart = requestPage.total === 0 ? 0 : requestPage.offset + 1;
  const pageEnd = Math.min(requestPage.total, requestPage.offset + requests.length);
  const canGoPrevious = requestPage.offset > 0;
  const canGoNext = requestPage.offset + requestPage.limit < requestPage.total;

  const refreshQueue = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingQueue(true);
    setErrorMessage(null);

    try {
      const nextPage = await listIssueRequestReviewQueue(getToken, {
        assignedTo: assignmentFilter,
        duplicateCheckStatus:
          duplicateFilter === "all" ? undefined : duplicateFilter,
        createdAfter: createdAfterForAgeFilter(ageFilter),
        limit: requestPage.limit,
        offset: nextOffset,
        search: queueSearch,
        scope: scopeFilter === "all" ? undefined : scopeFilter,
        topic: topicFilter === "all" ? undefined : topicFilter,
      });
      setRequestPage(nextPage);
      setSelectedRequestId((current) => {
        if (nextPage.items.some((request) => request.id === current)) {
          return current;
        }
        return nextPage.items[0]?.id ?? null;
      });
    } catch {
      setErrorMessage("Could not load the moderation queue.");
    } finally {
      setIsLoadingQueue(false);
    }
  }, [
    assignmentFilter,
    canReview,
    ageFilter,
    duplicateFilter,
    getToken,
    queueSearch,
    requestPage.limit,
    scopeFilter,
    topicFilter,
  ]);

  useEffect(() => {
    if (!canReview) return;
    const timeoutId = window.setTimeout(() => {
      void refreshQueue(0);
    }, 300);

    return () => window.clearTimeout(timeoutId);
  }, [canReview, refreshQueue]);

  useEffect(() => {
    if (!canAssign) return;
    let isCurrent = true;

    async function loadReviewers() {
      setIsLoadingReviewers(true);
      try {
        const nextReviewers = await listIssueRequestReviewers(getToken);
        if (isCurrent) {
          setReviewers(nextReviewers);
        }
      } catch {
        if (isCurrent) {
          setErrorMessage("Could not load reviewers.");
        }
      } finally {
        if (isCurrent) {
          setIsLoadingReviewers(false);
        }
      }
    }

    void loadReviewers();

    return () => {
      isCurrent = false;
    };
  }, [canAssign, getToken]);

  async function assignReviewer(
    issueRequestId: string,
    assignedReviewerUserId: string | null,
  ) {
    setAssignmentActionId(issueRequestId);
    setErrorMessage(null);

    try {
      await assignIssueRequestReviewer(
        issueRequestId,
        assignedReviewerUserId,
        getToken,
      );
      await refreshQueue(requestPage.offset);
    } catch {
      setErrorMessage("Could not save reviewer assignment.");
    } finally {
      setAssignmentActionId(null);
    }
  }

  async function reviewRequest(
    issueRequestId: string,
    status: "approved" | "rejected",
  ) {
    const reason = reviewReasons[issueRequestId]?.trim() ?? "";
    if (status === "rejected" && !reason) {
      setErrorMessage("Add a reason before rejecting this request.");
      return;
    }

    setActionId(issueRequestId);
    setErrorMessage(null);

    try {
      await reviewIssueRequest(
        issueRequestId,
        {
          status,
          review_reason: reason,
        },
        getToken,
      );
      setReviewReasons((current) => {
        const next = { ...current };
        delete next[issueRequestId];
        return next;
      });
      await refreshQueue(requestPage.offset);
    } catch {
      setErrorMessage("Could not save the review decision.");
    } finally {
      setActionId(null);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Moderation</p>
        <h1 className="mt-1 font-serif text-2xl font-semibold">Review issue requests.</h1>
      </header>

      <section className="space-y-4 px-4 py-5 pb-24">
        {isUserLoading ? (
          <StatusPanel icon="material-symbols:progress-activity" title="Loading permissions" />
        ) : null}

        {!isUserLoading && !canReview ? (
          <StatusPanel
            icon="material-symbols:lock-rounded"
            title="You do not have moderation access."
          />
        ) : null}

        {canReview ? (
          <>
            {errorMessage ? (
              <p className="rounded-2xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
                {errorMessage}
              </p>
            ) : null}

            <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Submitted requests</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Review one selected request at a time.
                  </p>
                </div>
                {isLoadingQueue ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 border-b border-border/25 p-3 dark:border-white/8 md:grid-cols-2 xl:grid-cols-[minmax(16rem,1fr)_12rem_13rem_8rem]">
                <label className="relative block">
                  <span className="sr-only">Search issue requests</span>
                  <Icon
                    icon="material-symbols:search-rounded"
                    className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
                    aria-hidden="true"
                  />
                  <input
                    value={queueSearch}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setQueueSearch(event.target.value);
                    }}
                    placeholder="Search title, place, topic, or facts"
                    className="h-10 w-full rounded-lg bg-background pl-9 pr-3 text-sm outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand"
                  />
                </label>

                <label>
                  <span className="sr-only">Assignment filter</span>
                  <select
                    value={assignmentFilter}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setAssignmentFilter(event.target.value as AssignedToFilter);
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All owners</option>
                    <option value="me">Assigned to me</option>
                    <option value="unassigned">Unassigned</option>
                  </select>
                </label>

                <label>
                  <span className="sr-only">Duplicate filter</span>
                  <select
                    value={duplicateFilter}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setDuplicateFilter(
                        event.target.value as "all" | DuplicateCheckStatus,
                      );
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All duplicate checks</option>
                    <option value="clear">Clear</option>
                    <option value="possible_duplicate">Possible duplicate</option>
                    <option value="not_checked">Not checked</option>
                  </select>
                </label>

                <label>
                  <span className="sr-only">Age filter</span>
                  <select
                    value={ageFilter}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setAgeFilter(event.target.value as AgeFilter);
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    {ageFilters.map((filter) => (
                      <option key={filter.value} value={filter.value}>
                        {filter.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  <span className="sr-only">Page size</span>
                  <select
                    value={requestPage.limit}
                    onChange={(event) =>
                      setRequestPage((current) => ({
                        ...current,
                        limit: Number(event.target.value),
                        offset: 0,
                      }))
                    }
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    {[25, 50, 100].map((size) => (
                      <option key={size} value={size}>
                        {size} / page
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="grid min-h-[30rem] lg:grid-cols-[minmax(0,1fr)_24rem]">
                <div className="overflow-x-auto">
                  <table className="min-w-[880px] table-fixed text-left text-sm">
                    <thead className="border-b border-border/25 bg-muted/20 text-[11px] font-bold uppercase tracking-[0.12em] text-muted-foreground dark:border-white/8">
                      <tr>
                        <th className="w-[32%] px-4 py-3">Issue</th>
                        <th className="w-[16%] px-3 py-3">Place</th>
                        <th className="w-[12%] px-3 py-3">Topic</th>
                        <th className="w-[16%] px-3 py-3">Reviewer</th>
                        <th className="w-[12%] px-3 py-3">Duplicate</th>
                        <th className="w-[12%] px-3 py-3">Submitted</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border/20 dark:divide-white/8">
                      {!isLoadingQueue && requests.length === 0 ? (
                        <tr>
                          <td
                            colSpan={6}
                            className="px-4 py-8 text-center text-sm font-medium text-muted-foreground"
                          >
                            No submitted issue requests.
                          </td>
                        </tr>
                      ) : null}

                      {requests.map((request) => {
                        const isSelected = selectedRequest?.id === request.id;
                        return (
                          <tr
                            key={request.id}
                            className={isSelected ? "bg-brand/8" : "bg-background/35"}
                          >
                            <td className="px-4 py-3">
                              <button
                                type="button"
                                onClick={() => setSelectedRequestId(request.id)}
                                className="block w-full min-w-0 cursor-pointer text-left"
                              >
                                <span className="block truncate font-bold">
                                  {request.title}
                                </span>
                                <span className="mt-0.5 block line-clamp-1 text-xs text-muted-foreground">
                                  {request.description}
                                </span>
                              </button>
                            </td>
                            <td className="px-3 py-3 text-xs font-medium text-muted-foreground">
                              <span className="line-clamp-2">{request.location}</span>
                            </td>
                            <td className="px-3 py-3">
                              <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
                                {request.topic}
                              </span>
                            </td>
                            <td className="px-3 py-3 text-xs font-semibold text-muted-foreground">
                              <span className="line-clamp-2">
                                {reviewerNameForRequest(request, reviewerById)}
                              </span>
                            </td>
                            <td className="px-3 py-3">
                              <DuplicateBadge status={request.duplicate_check_status} />
                            </td>
                            <td className="px-3 py-3 text-xs font-medium text-muted-foreground">
                              {formatDate(request.created_at)}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                <IssueReviewPanel
                  actionId={actionId}
                  assignmentActionId={assignmentActionId}
                  canAssign={canAssign}
                  isLoadingReviewers={isLoadingReviewers}
                  request={selectedRequest}
                  reviewerById={reviewerById}
                  reviewers={reviewers}
                  reviewReason={selectedRequest ? reviewReasons[selectedRequest.id] ?? "" : ""}
                  onAssign={(assignedReviewerUserId) => {
                    if (!selectedRequest) return;
                    void assignReviewer(selectedRequest.id, assignedReviewerUserId);
                  }}
                  onReasonChange={(value) => {
                    if (!selectedRequest) return;
                    setReviewReasons((current) => ({
                      ...current,
                      [selectedRequest.id]: value,
                    }));
                  }}
                  onReview={(status) => {
                    if (!selectedRequest) return;
                    void reviewRequest(selectedRequest.id, status);
                  }}
                />
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
                <span className="font-medium">
                  Showing {pageStart}-{pageEnd} of {requestPage.total}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoPrevious || isLoadingQueue}
                    onClick={() =>
                      void refreshQueue(Math.max(0, requestPage.offset - requestPage.limit))
                    }
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    <Icon icon="material-symbols:chevron-left-rounded" className="size-4" aria-hidden="true" />
                    Previous
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoNext || isLoadingQueue}
                    onClick={() => void refreshQueue(requestPage.offset + requestPage.limit)}
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    Next
                    <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </section>
          </>
        ) : null}
      </section>
    </>
  );
}

function StatusPanel({ icon, title }: { icon: string; title: string }) {
  return (
    <div className="flex items-center gap-3 rounded-3xl bg-muted/20 p-4 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-5 text-brand" aria-hidden="true" />
      {title}
    </div>
  );
}

function IssueReviewPanel({
  actionId,
  assignmentActionId,
  canAssign,
  isLoadingReviewers,
  request,
  reviewerById,
  reviewers,
  reviewReason,
  onAssign,
  onReasonChange,
  onReview,
}: {
  actionId: string | null;
  assignmentActionId: string | null;
  canAssign: boolean;
  isLoadingReviewers: boolean;
  request: IssueRequest | null;
  reviewerById: Map<string, IssueRequestReviewer>;
  reviewers: IssueRequestReviewer[];
  reviewReason: string;
  onAssign: (assignedReviewerUserId: string | null) => void;
  onReasonChange: (value: string) => void;
  onReview: (status: "approved" | "rejected") => void;
}) {
  if (!request) {
    return (
      <aside className="border-t border-border/25 p-4 dark:border-white/8 lg:border-l lg:border-t-0">
        <StatusPanel
          icon="material-symbols:task-alt-rounded"
          title="Select a request to review."
        />
      </aside>
    );
  }

  const isActing = actionId === request.id;
  const isAssigning = assignmentActionId === request.id;
  const assignedReviewer = request.assigned_reviewer_user_id
    ? reviewerById.get(request.assigned_reviewer_user_id)
    : null;

  return (
    <aside className="border-t border-border/25 bg-background/45 p-4 dark:border-white/8 lg:border-l lg:border-t-0">
      <div className="sticky top-24 space-y-4">
        <div>
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
              {request.topic}
            </span>
            <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold text-muted-foreground">
              {request.scope}
            </span>
            <DuplicateBadge status={request.duplicate_check_status} />
          </div>
          <h2 className="text-base font-black leading-6">{request.title}</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            {request.description}
          </p>
        </div>

        <div className="space-y-2 rounded-lg bg-muted/20 p-3 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          <p className="flex items-center gap-2">
            <Icon icon="material-symbols:location-on-rounded" className="size-4 text-brand" aria-hidden="true" />
            {request.location}
          </p>
          {request.latitude !== null && request.longitude !== null ? (
            <p className="flex items-center gap-2">
              <Icon icon="material-symbols:my-location-rounded" className="size-4 text-brand" aria-hidden="true" />
              {request.latitude.toFixed(5)}, {request.longitude.toFixed(5)}
            </p>
          ) : null}
          <p className="flex items-center gap-2">
            <Icon icon="material-symbols:schedule-rounded" className="size-4 text-brand" aria-hidden="true" />
            Submitted {formatDate(request.created_at)}
          </p>
        </div>

        <label className="block space-y-2 rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <span className="flex items-center justify-between gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Reviewer
            {isAssigning ? (
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin text-brand"
                aria-hidden="true"
              />
            ) : null}
          </span>
          <select
            value={request.assigned_reviewer_user_id ?? "unassigned"}
            disabled={!canAssign || isLoadingReviewers || isAssigning}
            onChange={(event) => {
              onAssign(
                event.target.value === "unassigned" ? null : event.target.value,
              );
            }}
            className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-60"
          >
            <option value="unassigned">Unassigned</option>
            {request.assigned_reviewer_user_id && !assignedReviewer ? (
              <option value={request.assigned_reviewer_user_id}>
                Current reviewer
              </option>
            ) : null}
            {reviewers.map((reviewer) => (
              <option key={reviewer.id} value={reviewer.id}>
                {reviewerLabel(reviewer)}
              </option>
            ))}
          </select>
        </label>

        {request.duplicate_check_status === "possible_duplicate" ? (
          <div className="rounded-lg bg-amber-500/10 p-3 text-xs leading-5 text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
            <p className="flex items-center gap-2 font-bold">
              <Icon icon="material-symbols:content-copy-outline-rounded" className="size-4" aria-hidden="true" />
              Possible duplicate
            </p>
            <p className="mt-1">
              Compare with request {request.possible_duplicate_issue_request_id}.
            </p>
          </div>
        ) : null}

        {request.evidence_note ? (
          <div className="rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Evidence note
            </p>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              {request.evidence_note}
            </p>
          </div>
        ) : null}

        <label className="block space-y-2">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Decision reason
          </span>
          <textarea
            value={reviewReason}
            onChange={(event) => onReasonChange(event.target.value)}
            rows={4}
            placeholder="Required when rejecting. Useful for approvals too."
            className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 focus:ring-brand"
          />
        </label>

        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-1">
          <Button
            type="button"
            variant="secondary"
            disabled={isActing}
            onClick={() => onReview("rejected")}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
            Reject
          </Button>
          <Button
            type="button"
            className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
            disabled={isActing}
            onClick={() => onReview("approved")}
          >
            <Icon icon="material-symbols:check-rounded" className="size-4" aria-hidden="true" />
            Approve
          </Button>
        </div>
      </div>
    </aside>
  );
}

function DuplicateBadge({ status }: { status: DuplicateCheckStatus }) {
  if (status === "possible_duplicate") {
    return (
      <span className="rounded-full bg-amber-500/10 px-2 py-1 text-[11px] font-bold text-amber-700 dark:text-amber-300">
        Duplicate
      </span>
    );
  }

  if (status === "clear") {
    return (
      <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
        Clear
      </span>
    );
  }

  return (
    <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold text-muted-foreground">
      Not checked
    </span>
  );
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

function reviewerNameForRequest(
  request: IssueRequest,
  reviewerById: Map<string, IssueRequestReviewer>,
) {
  if (!request.assigned_reviewer_user_id) {
    return "Unassigned";
  }

  const reviewer = reviewerById.get(request.assigned_reviewer_user_id);
  if (!reviewer) {
    return "Assigned reviewer";
  }

  return reviewerLabel(reviewer);
}

function reviewerLabel(reviewer: IssueRequestReviewer) {
  return reviewer.display_name || reviewer.email || "Reviewer";
}
