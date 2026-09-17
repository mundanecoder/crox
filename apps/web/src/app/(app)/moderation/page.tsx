/* eslint-disable @next/next/no-img-element -- Safety frames use short-lived signed storage URLs. */
"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  IssueAttachmentList,
  type IssueAttachmentSummary,
} from "@/components/app/issue-attachment-list";
import { TableBodySkeleton } from "@/components/app/loading-skeletons";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  assignIssueRequestReviewer,
  deleteIssueRequest,
  listIssueRequestReviewers,
  listIssueRequestReviewQueue,
  reviewIssueRequest,
  type AssignedToFilter,
  type DuplicateCheckStatus,
  type IssueRequest,
  type IssueRequestReviewer,
} from "@/lib/crox-issue-requests";
import {
  listIssueChallengeReviewQueue,
  listIssueCommentReviewQueue,
  listIssueHelpApplicationReviewQueue,
  listContentReportReviewQueue,
  listModerationIssues,
  applyContentReportTargetAction,
  reviewContentReport,
  reviewIssueChallenge,
  reviewIssueComment,
  reviewIssueHelpApplication,
  updateModerationIssueRoomPolicy,
  updateModerationIssueStatus,
  type Issue,
  type IssueContentReport,
  type IssueContentReportStatus,
  type IssueContentReportTargetType,
  type IssueHelpApplication,
  type PublicIssueChallenge,
  type PublicIssueComment,
} from "@/lib/crox-issues";
import { can, type CroxUser } from "@/lib/crox-permissions";
import {
  affectedGroupLabel,
  clipPolicyOptions,
  commentPolicyOptions,
  creatorIdentityPolicyOptions,
  desiredOutcomeLabel,
  evidencePolicyOptions,
  issueOwnershipLabel,
  issueOwnershipOptions,
  issueTypeLabel,
  roomIntentLabel,
  roomTypeLabel,
  roomPolicyLabel,
  type IssueClipPolicy,
  type IssueCommentPolicy,
  type IssueCreatorIdentityPolicy,
  type IssueEvidencePolicy,
  type IssueOwnershipMode,
  urgencyLabel,
} from "@/lib/issue-brief";
import { issueHelpLabel, issueHelpOptions } from "@/lib/issue-help";
import { issueScopeOptions, issueTopicOptions } from "@/lib/issue-taxonomy";
import { cn } from "@/lib/utils";

const issueScopes = issueScopeOptions.map((scope) => scope.label);
const issueStatusFilters = [
  { value: "all", label: "All statuses" },
  { value: "open", label: "Public" },
  { value: "archived", label: "Hidden" },
  { value: "resolved", label: "Resolved" },
] as const;

const ageFilters = [
  { value: "all", label: "All ages", days: null },
  { value: "today", label: "Today", days: 1 },
  { value: "7d", label: "Last 7 days", days: 7 },
  { value: "30d", label: "Last 30 days", days: 30 },
] as const;

type AgeFilter = (typeof ageFilters)[number]["value"];
type IssueRoomPolicyDraft = {
  ownership_mode: IssueOwnershipMode;
  comments_policy: IssueCommentPolicy;
  evidence_policy: IssueEvidencePolicy;
  clips_policy: IssueClipPolicy;
  creator_identity_policy: IssueCreatorIdentityPolicy;
};

const contentReportStatusFilters = [
  { value: "pending_review", label: "Pending" },
  { value: "dismissed", label: "Dismissed" },
  { value: "actioned", label: "Actioned" },
] as const;

const contentReportTargetFilters = [
  { value: "all", label: "All content" },
  { value: "issue", label: "Issue rooms" },
  { value: "comment", label: "Comments" },
  { value: "video_update", label: "Clips" },
] as const;

export default function ModerationPage() {
  const { getToken } = useAuth();
  const { user, isLoading: isUserLoading } = useCurrentCroxUser();
  const [requestPage, setRequestPage] = useState({
    items: [] as IssueRequest[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [commentPage, setCommentPage] = useState({
    items: [] as PublicIssueComment[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [challengePage, setChallengePage] = useState({
    items: [] as PublicIssueChallenge[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [helpApplicationPage, setHelpApplicationPage] = useState({
    items: [] as IssueHelpApplication[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [issuePage, setIssuePage] = useState({
    items: [] as Issue[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [contentReportPage, setContentReportPage] = useState({
    items: [] as IssueContentReport[],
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
  const [topicFilter, setTopicFilter] = useState("all");
  const [scopeFilter, setScopeFilter] = useState("all");
  const [ageFilter, setAgeFilter] = useState<AgeFilter>("all");
  const [reviewers, setReviewers] = useState<IssueRequestReviewer[]>([]);
  const [reviewReasons, setReviewReasons] = useState<Record<string, string>>({});
  const [approvedHelpTypes, setApprovedHelpTypes] = useState<Record<string, string[]>>({});
  const [attachmentSummaries, setAttachmentSummaries] = useState<
    Record<string, IssueAttachmentSummary>
  >({});
  const [commentReviewReasons, setCommentReviewReasons] = useState<Record<string, string>>({});
  const [challengeReviewReasons, setChallengeReviewReasons] = useState<Record<string, string>>({});
  const [issueVisibilityReasons, setIssueVisibilityReasons] = useState<Record<string, string>>({});
  const [issuePolicyReasons, setIssuePolicyReasons] = useState<Record<string, string>>({});
  const [issuePolicyDrafts, setIssuePolicyDrafts] = useState<
    Record<string, IssueRoomPolicyDraft>
  >({});
  const [contentReportActionReasons, setContentReportActionReasons] = useState<Record<string, string>>({});
  const [issueSearch, setIssueSearch] = useState("");
  const [issueStatusFilter, setIssueStatusFilter] =
    useState<(typeof issueStatusFilters)[number]["value"]>("all");
  const [contentReportStatusFilter, setContentReportStatusFilter] =
    useState<IssueContentReportStatus>("pending_review");
  const [contentReportTargetFilter, setContentReportTargetFilter] =
    useState<IssueContentReportTargetType | "all">("all");
  const [isLoadingQueue, setIsLoadingQueue] = useState(false);
  const [isLoadingComments, setIsLoadingComments] = useState(false);
  const [isLoadingChallenges, setIsLoadingChallenges] = useState(false);
  const [isLoadingHelpApplications, setIsLoadingHelpApplications] = useState(false);
  const [isLoadingIssues, setIsLoadingIssues] = useState(false);
  const [isLoadingContentReports, setIsLoadingContentReports] = useState(false);
  const [isLoadingReviewers, setIsLoadingReviewers] = useState(false);
  const [actionId, setActionId] = useState<string | null>(null);
  const [commentActionId, setCommentActionId] = useState<string | null>(null);
  const [challengeActionId, setChallengeActionId] = useState<string | null>(null);
  const [helpApplicationActionId, setHelpApplicationActionId] = useState<string | null>(null);
  const [issueActionSlug, setIssueActionSlug] = useState<string | null>(null);
  const [issuePolicyActionSlug, setIssuePolicyActionSlug] = useState<string | null>(null);
  const [contentReportActionId, setContentReportActionId] = useState<string | null>(null);
  const [assignmentActionId, setAssignmentActionId] = useState<string | null>(null);
  const [deleteActionId, setDeleteActionId] = useState<string | null>(null);
  const [isReviewWorkspaceOpen, setIsReviewWorkspaceOpen] = useState(false);
  const [isIssueRoomsWorkspaceOpen, setIsIssueRoomsWorkspaceOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const canReview = can(user, "issue_request:review_issue_request");
  const canAssign = can(user, "issue_request:assign_reviewer");
  const reviewScopeSummary = useMemo(() => moderatorReviewScopeSummary(user), [user]);
  const requests = requestPage.items;
  const comments = commentPage.items;
  const challenges = challengePage.items;
  const helpApplications = helpApplicationPage.items;
  const moderationIssues = issuePage.items;
  const contentReports = contentReportPage.items;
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
  const commentPageStart = commentPage.total === 0 ? 0 : commentPage.offset + 1;
  const commentPageEnd = Math.min(commentPage.total, commentPage.offset + comments.length);
  const canGoPreviousComments = commentPage.offset > 0;
  const canGoNextComments = commentPage.offset + commentPage.limit < commentPage.total;
  const challengePageStart = challengePage.total === 0 ? 0 : challengePage.offset + 1;
  const challengePageEnd = Math.min(
    challengePage.total,
    challengePage.offset + challenges.length,
  );
  const canGoPreviousChallenges = challengePage.offset > 0;
  const canGoNextChallenges =
    challengePage.offset + challengePage.limit < challengePage.total;
  const helpApplicationPageStart =
    helpApplicationPage.total === 0 ? 0 : helpApplicationPage.offset + 1;
  const helpApplicationPageEnd = Math.min(
    helpApplicationPage.total,
    helpApplicationPage.offset + helpApplications.length,
  );
  const canGoPreviousHelpApplications = helpApplicationPage.offset > 0;
  const canGoNextHelpApplications =
    helpApplicationPage.offset + helpApplicationPage.limit < helpApplicationPage.total;
  const issuePageStart = issuePage.total === 0 ? 0 : issuePage.offset + 1;
  const issuePageEnd = Math.min(issuePage.total, issuePage.offset + moderationIssues.length);
  const canGoPreviousIssues = issuePage.offset > 0;
  const canGoNextIssues = issuePage.offset + issuePage.limit < issuePage.total;
  const contentReportPageStart =
    contentReportPage.total === 0 ? 0 : contentReportPage.offset + 1;
  const contentReportPageEnd = Math.min(
    contentReportPage.total,
    contentReportPage.offset + contentReports.length,
  );
  const canGoPreviousContentReports = contentReportPage.offset > 0;
  const canGoNextContentReports =
    contentReportPage.offset + contentReportPage.limit < contentReportPage.total;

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

  const refreshCommentQueue = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingComments(true);
    setErrorMessage(null);

    try {
      const nextPage = await listIssueCommentReviewQueue(getToken, {
        limit: commentPage.limit,
        offset: nextOffset,
      });
      setCommentPage(nextPage);
    } catch {
      setErrorMessage("Could not load the comment review queue.");
    } finally {
      setIsLoadingComments(false);
    }
  }, [canReview, commentPage.limit, getToken]);

  const refreshChallengeQueue = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingChallenges(true);
    setErrorMessage(null);

    try {
      const nextPage = await listIssueChallengeReviewQueue(getToken, {
        limit: challengePage.limit,
        offset: nextOffset,
      });
      setChallengePage(nextPage);
    } catch {
      setErrorMessage("Could not load the challenge review queue.");
    } finally {
      setIsLoadingChallenges(false);
    }
  }, [canReview, challengePage.limit, getToken]);

  const refreshHelpApplicationQueue = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingHelpApplications(true);
    setErrorMessage(null);

    try {
      const nextPage = await listIssueHelpApplicationReviewQueue(getToken, {
        limit: helpApplicationPage.limit,
        offset: nextOffset,
      });
      setHelpApplicationPage(nextPage);
    } catch {
      setErrorMessage("Could not load the help offer review queue.");
    } finally {
      setIsLoadingHelpApplications(false);
    }
  }, [canReview, getToken, helpApplicationPage.limit]);

  const refreshIssueRooms = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingIssues(true);
    setErrorMessage(null);

    try {
      const nextPage = await listModerationIssues(getToken, {
        limit: issuePage.limit,
        offset: nextOffset,
        search: issueSearch,
        status: issueStatusFilter,
      });
      setIssuePage(nextPage);
    } catch {
      setErrorMessage("Could not load public issue rooms.");
    } finally {
      setIsLoadingIssues(false);
    }
  }, [canReview, getToken, issuePage.limit, issueSearch, issueStatusFilter]);

  const refreshContentReportQueue = useCallback(async (nextOffset: number) => {
    if (!canReview) return;

    setIsLoadingContentReports(true);
    setErrorMessage(null);

    try {
      const nextPage = await listContentReportReviewQueue(getToken, {
        limit: contentReportPage.limit,
        offset: nextOffset,
        status: contentReportStatusFilter,
        targetType: contentReportTargetFilter,
      });
      setContentReportPage(nextPage);
    } catch {
      setErrorMessage("Could not load reported content.");
    } finally {
      setIsLoadingContentReports(false);
    }
  }, [
    canReview,
    contentReportPage.limit,
    contentReportStatusFilter,
    contentReportTargetFilter,
    getToken,
  ]);

  useEffect(() => {
    if (!canReview) return;
    const timeoutId = window.setTimeout(() => {
      void refreshQueue(0);
      void refreshCommentQueue(0);
      void refreshChallengeQueue(0);
      void refreshHelpApplicationQueue(0);
      void refreshIssueRooms(0);
      void refreshContentReportQueue(0);
    }, 300);

    return () => window.clearTimeout(timeoutId);
  }, [
    canReview,
    refreshChallengeQueue,
    refreshCommentQueue,
    refreshContentReportQueue,
    refreshHelpApplicationQueue,
    refreshIssueRooms,
    refreshQueue,
  ]);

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
    const request = requests.find((item) => item.id === issueRequestId);
    const requestedHelpTypes = request ? helpTypesForReview(request) : [];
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
          approved_help_types:
            status === "approved"
              ? approvedHelpTypes[issueRequestId] ?? requestedHelpTypes
              : undefined,
        },
        getToken,
      );
      setReviewReasons((current) => {
        const next = { ...current };
        delete next[issueRequestId];
        return next;
      });
      setApprovedHelpTypes((current) => {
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

  async function deleteRequest(issueRequestId: string) {
    const confirmed = window.confirm(
      "Delete this request and its attached files from the moderation queue? Public approved rooms are protected.",
    );
    if (!confirmed) return;

    setDeleteActionId(issueRequestId);
    setErrorMessage(null);

    try {
      await deleteIssueRequest(issueRequestId, getToken);
      setReviewReasons((current) => {
        const next = { ...current };
        delete next[issueRequestId];
        return next;
      });
      setApprovedHelpTypes((current) => {
        const next = { ...current };
        delete next[issueRequestId];
        return next;
      });
      setAttachmentSummaries((current) => {
        const next = { ...current };
        delete next[issueRequestId];
        return next;
      });
      await refreshQueue(requestPage.offset);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Could not delete the request.",
      );
    } finally {
      setDeleteActionId(null);
    }
  }

  async function reviewComment(
    commentId: string,
    status: "visible" | "rejected" | "hidden",
  ) {
    const reason = commentReviewReasons[commentId]?.trim() ?? "";
    if (status !== "visible" && !reason) {
      setErrorMessage("Add a reason before hiding or rejecting this comment.");
      return;
    }

    setCommentActionId(commentId);
    setErrorMessage(null);

    try {
      await reviewIssueComment(
        commentId,
        {
          status,
          review_reason: reason,
        },
        getToken,
      );
      setCommentReviewReasons((current) => {
        const next = { ...current };
        delete next[commentId];
        return next;
      });
      await refreshCommentQueue(commentPage.offset);
    } catch {
      setErrorMessage("Could not save the comment review decision.");
    } finally {
      setCommentActionId(null);
    }
  }

  async function reviewChallenge(
    challengeId: string,
    status: "accepted" | "rejected",
  ) {
    const reason = challengeReviewReasons[challengeId]?.trim() ?? "";
    if (status === "rejected" && !reason) {
      setErrorMessage("Add a reason before rejecting this challenge.");
      return;
    }

    setChallengeActionId(challengeId);
    setErrorMessage(null);

    try {
      await reviewIssueChallenge(
        challengeId,
        {
          status,
          review_reason: reason,
        },
        getToken,
      );
      setChallengeReviewReasons((current) => {
        const next = { ...current };
        delete next[challengeId];
        return next;
      });
      await refreshChallengeQueue(challengePage.offset);
    } catch {
      setErrorMessage("Could not save the challenge review decision.");
    } finally {
      setChallengeActionId(null);
    }
  }

  async function reviewHelpApplication(
    applicationId: string,
    status: "approved" | "rejected",
  ) {
    setHelpApplicationActionId(applicationId);
    setErrorMessage(null);

    try {
      await reviewIssueHelpApplication(
        applicationId,
        {
          status,
          review_reason:
            status === "approved"
              ? "Approved for this issue help slot."
              : "Not approved for this issue help slot.",
        },
        getToken,
      );
      await refreshHelpApplicationQueue(helpApplicationPage.offset);
    } catch {
      setErrorMessage("Could not save the help offer review decision.");
    } finally {
      setHelpApplicationActionId(null);
    }
  }

  async function updateIssueVisibility(
    issue: Issue,
    nextStatus: "open" | "archived",
  ) {
    const reason = issueVisibilityReasons[issue.slug]?.trim() ?? "";
    if (!reason) {
      setErrorMessage("Add a reason before changing issue visibility.");
      return;
    }

    setIssueActionSlug(issue.slug);
    setErrorMessage(null);

    try {
      await updateModerationIssueStatus(
        issue.slug,
        {
          status: nextStatus,
          reason,
        },
        getToken,
      );
      setIssueVisibilityReasons((current) => {
        const next = { ...current };
        delete next[issue.slug];
        return next;
      });
      await refreshIssueRooms(issuePage.offset);
    } catch {
      setErrorMessage("Could not change issue visibility.");
    } finally {
      setIssueActionSlug(null);
    }
  }

  function updateIssuePolicyDraft(
    issue: Issue,
    patch: Partial<IssueRoomPolicyDraft>,
  ) {
    setIssuePolicyDrafts((current) => {
      const existing = current[issue.slug];
      const base = existing ?? {
        ownership_mode: issue.ownership_mode,
        comments_policy: issue.comments_policy,
        evidence_policy: issue.evidence_policy,
        clips_policy: issue.clips_policy,
        creator_identity_policy: issue.creator_identity_policy,
      };

      return {
        ...current,
        [issue.slug]: {
          ...base,
          ...patch,
        },
      };
    });
  }

  async function updateIssueRoomPolicy(issue: Issue) {
    const reason = issuePolicyReasons[issue.slug]?.trim() ?? "";
    if (!reason) {
      setErrorMessage("Add a reason before changing room contribution policy.");
      return;
    }

    const draft = issuePolicyDrafts[issue.slug] ?? {
      ownership_mode: issue.ownership_mode,
      comments_policy: issue.comments_policy,
      evidence_policy: issue.evidence_policy,
      clips_policy: issue.clips_policy,
      creator_identity_policy: issue.creator_identity_policy,
    };

    setIssuePolicyActionSlug(issue.slug);
    setErrorMessage(null);

    try {
      await updateModerationIssueRoomPolicy(
        issue.slug,
        {
          ...draft,
          reason,
        },
        getToken,
      );
      setIssuePolicyReasons((current) => {
        const next = { ...current };
        delete next[issue.slug];
        return next;
      });
      setIssuePolicyDrafts((current) => {
        const next = { ...current };
        delete next[issue.slug];
        return next;
      });
      await refreshIssueRooms(issuePage.offset);
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not change issue room policy.",
      );
    } finally {
      setIssuePolicyActionSlug(null);
    }
  }

  async function reviewReportedContent(
    report: IssueContentReport,
    nextStatus: Exclude<IssueContentReportStatus, "pending_review">,
  ) {
    const reason = contentReportActionReasons[report.id]?.trim() ?? "";
    if (nextStatus === "actioned" && !reason) {
      setErrorMessage("Add a structured reason before updating reported content.");
      return;
    }

    setContentReportActionId(report.id);
    setErrorMessage(null);

    try {
      if (nextStatus === "actioned") {
        const action =
          report.target_type === "video_update" && report.target_status === "hidden"
            ? "restore"
            : "hide";
        await applyContentReportTargetAction(
          report,
          {
            action,
            reason,
          },
          getToken,
        );
      } else {
        await reviewContentReport(
          report,
          {
            status: nextStatus,
            review_reason: reason || "Moderator reviewed this report and dismissed it.",
          },
          getToken,
        );
      }
      setContentReportActionReasons((current) => {
        const next = { ...current };
        delete next[report.id];
        return next;
      });
      await refreshContentReportQueue(contentReportPage.offset);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Could not update the report.",
      );
    } finally {
      setContentReportActionId(null);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Moderation</p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">Review issue requests.</h1>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
              Triage new requests and pending edits before anything changes in the public feed.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="grid grid-cols-3 overflow-hidden rounded-lg bg-muted/20 text-center ring-1 ring-border/20 dark:ring-white/8">
              <MetricCell label="Queue" value={requestPage.total} />
              <MetricCell label="Shown" value={requests.length} />
              <MetricCell label="Page" value={Math.floor(requestPage.offset / requestPage.limit) + 1} />
            </div>
            {canReview ? (
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => setIsReviewWorkspaceOpen(true)}
              >
                <Icon icon="material-symbols:open-in-full-rounded" className="size-4" aria-hidden="true" />
                Expand
              </Button>
            ) : null}
          </div>
        </div>
      </header>

      <section className="space-y-4 px-4 py-5 pb-24 sm:px-6">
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

            {isReviewWorkspaceOpen ? (
              <div
                className="fixed inset-0 z-40 bg-background/72 backdrop-blur-sm"
                aria-hidden="true"
                onClick={() => setIsReviewWorkspaceOpen(false)}
              />
            ) : null}

            <section
              role={isReviewWorkspaceOpen ? "dialog" : undefined}
              aria-modal={isReviewWorkspaceOpen ? "true" : undefined}
              aria-label={isReviewWorkspaceOpen ? "Expanded moderation workspace" : undefined}
              className={
                isReviewWorkspaceOpen
                  ? "fixed inset-3 z-50 flex flex-col overflow-hidden rounded-xl bg-background shadow-2xl ring-1 ring-border/35 dark:ring-white/10 sm:inset-5"
                  : "overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8"
              }
            >
              {isReviewWorkspaceOpen ? (
                <div className="flex items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand">
                      Expanded review
                    </p>
                    <h2 className="text-sm font-bold">Moderation workspace</h2>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={() => setIsReviewWorkspaceOpen(false)}
                  >
                    <Icon icon="material-symbols:close-fullscreen-rounded" className="size-4" aria-hidden="true" />
                    Close
                  </Button>
                </div>
              ) : null}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Submitted requests</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {reviewScopeSummary ?? "Review one selected request at a time."}
                  </p>
                </div>
                {isLoadingQueue ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 border-b border-border/25 p-3 dark:border-white/8 md:grid-cols-2 xl:grid-cols-[minmax(18rem,1fr)_repeat(5,minmax(8rem,10rem))_8rem]">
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
                  <span className="sr-only">Topic filter</span>
                  <select
                    value={topicFilter}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setTopicFilter(event.target.value);
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All topics</option>
                    {issueTopicOptions.map((topic) => (
                      <option key={topic.value} value={topic.value}>
                        {topic.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  <span className="sr-only">Scope filter</span>
                  <select
                    value={scopeFilter}
                    onChange={(event) => {
                      setRequestPage((current) => ({ ...current, offset: 0 }));
                      setScopeFilter(event.target.value);
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All scopes</option>
                    {issueScopes.map((scope) => (
                      <option key={scope} value={scope}>
                        {scope}
                      </option>
                    ))}
                  </select>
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

              <div
                className={
                  isReviewWorkspaceOpen
                    ? "grid min-h-0 flex-1 lg:grid-cols-[23rem_minmax(0,1fr)] 2xl:grid-cols-[27rem_minmax(0,1fr)]"
                    : "grid min-h-[34rem]"
                }
              >
                <div
                  className={
                    isReviewWorkspaceOpen
                      ? "border-b border-border/25 bg-background/20 p-3 dark:border-white/8 lg:border-b-0 lg:border-r"
                      : "border-b border-border/25 bg-background/20 p-3 dark:border-white/8"
                  }
                >
                  <div className="mb-3 flex items-center justify-between gap-3">
                    <div>
                      <h3 className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                        Queue
                      </h3>
                      <p className="mt-1 text-xs text-muted-foreground">
                        Select one request to inspect.
                      </p>
                    </div>
                    {isLoadingQueue ? (
                      <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    ) : null}
                  </div>

                  <div
                    className={
                      isReviewWorkspaceOpen
                        ? "max-h-[calc(100vh-15rem)] min-h-[22rem] space-y-2 overflow-y-auto pr-1"
                        : "max-h-[28rem] min-h-[14rem] space-y-2 overflow-y-auto pr-1"
                    }
                  >
                    {isLoadingQueue ? (
                      <div className="overflow-hidden rounded-lg ring-1 ring-border/20 dark:ring-white/8">
                        <table className="w-full">
                          <tbody>
                            <TableBodySkeleton columns={1} rows={6} />
                          </tbody>
                        </table>
                      </div>
                    ) : null}

                    {!isLoadingQueue && requests.length === 0 ? (
                      <div className="rounded-lg bg-background/65 p-5 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                        {user?.platform_role === "moderator"
                          ? "No requests in your assigned area."
                          : "No submitted issue requests."}
                      </div>
                    ) : null}

                    {requests.map((request) => (
                      <RequestQueueCard
                        key={request.id}
                        request={request}
                        isSelected={selectedRequest?.id === request.id}
                        reviewerName={reviewerNameForRequest(request, reviewerById)}
                        onSelect={() => setSelectedRequestId(request.id)}
                      />
                    ))}
                  </div>
                </div>

                <IssueReviewPanel
                  actionId={actionId}
                  assignmentActionId={assignmentActionId}
                  canAssign={canAssign}
                  canDelete={user?.platform_role === "admin"}
                  deleteActionId={deleteActionId}
                  isExpanded={isReviewWorkspaceOpen}
                  isLoadingReviewers={isLoadingReviewers}
                  request={selectedRequest}
                  reviewerById={reviewerById}
                  reviewers={reviewers}
                  reviewReason={selectedRequest ? reviewReasons[selectedRequest.id] ?? "" : ""}
                  approvedHelpTypes={
                    selectedRequest
                      ? approvedHelpTypes[selectedRequest.id] ??
                        helpTypesForReview(selectedRequest)
                      : []
                  }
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
                  onApprovedHelpTypesChange={(values) => {
                    if (!selectedRequest) return;
                    setApprovedHelpTypes((current) => ({
                      ...current,
                      [selectedRequest.id]: values,
                    }));
                  }}
                  onDelete={() => {
                    if (!selectedRequest) return;
                    void deleteRequest(selectedRequest.id);
                  }}
                  attachmentSummary={
                    selectedRequest ? attachmentSummaries[selectedRequest.id] : undefined
                  }
                  onAttachmentSummaryChange={(summary) => {
                    if (!selectedRequest) return;
                    setAttachmentSummaries((current) => ({
                      ...current,
                      [selectedRequest.id]: summary,
                    }));
                  }}
                  onReview={(status) => {
                    if (!selectedRequest) return;
                    void reviewRequest(selectedRequest.id, status);
                  }}
                  onEvidenceReviewed={() => {
                    void refreshQueue(requestPage.offset);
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

            <ReportedContentSection
              actionId={contentReportActionId}
              canGoNext={canGoNextContentReports}
              canGoPrevious={canGoPreviousContentReports}
              isLoading={isLoadingContentReports}
              pageEnd={contentReportPageEnd}
              pageLimit={contentReportPage.limit}
              pageStart={contentReportPageStart}
              pageTotal={contentReportPage.total}
              reasonByReportId={contentReportActionReasons}
              reports={contentReports}
              statusFilter={contentReportStatusFilter}
              targetFilter={contentReportTargetFilter}
              onNext={() =>
                void refreshContentReportQueue(
                  contentReportPage.offset + contentReportPage.limit,
                )
              }
              onPageLimitChange={(value) =>
                setContentReportPage((current) => ({
                  ...current,
                  limit: value,
                  offset: 0,
                }))
              }
              onPrevious={() =>
                void refreshContentReportQueue(
                  Math.max(
                    0,
                    contentReportPage.offset - contentReportPage.limit,
                  ),
                )
              }
              onReview={(report, status) =>
                void reviewReportedContent(report, status)
              }
              onReasonChange={(reportId, value) =>
                setContentReportActionReasons((current) => ({
                  ...current,
                  [reportId]: value,
                }))
              }
              onStatusFilterChange={(value) => {
                setContentReportPage((current) => ({ ...current, offset: 0 }));
                setContentReportStatusFilter(value);
              }}
              onTargetFilterChange={(value) => {
                setContentReportPage((current) => ({ ...current, offset: 0 }));
                setContentReportTargetFilter(value);
              }}
            />

            <PublicIssueRoomsSection
              actionSlug={issueActionSlug}
              isExpanded={isIssueRoomsWorkspaceOpen}
              policyActionSlug={issuePolicyActionSlug}
              issues={moderationIssues}
              isLoading={isLoadingIssues}
              pageEnd={issuePageEnd}
              pageStart={issuePageStart}
              pageTotal={issuePage.total}
              pageLimit={issuePage.limit}
              search={issueSearch}
              statusFilter={issueStatusFilter}
              policyDrafts={issuePolicyDrafts}
              policyReasonBySlug={issuePolicyReasons}
              reasonBySlug={issueVisibilityReasons}
              canGoPrevious={canGoPreviousIssues}
              canGoNext={canGoNextIssues}
              onExpandedChange={setIsIssueRoomsWorkspaceOpen}
              onSearchChange={(value) => {
                setIssuePage((current) => ({ ...current, offset: 0 }));
                setIssueSearch(value);
              }}
              onStatusFilterChange={(value) => {
                setIssuePage((current) => ({ ...current, offset: 0 }));
                setIssueStatusFilter(value);
              }}
              onPageLimitChange={(value) =>
                setIssuePage((current) => ({ ...current, limit: value, offset: 0 }))
              }
              onReasonChange={(slug, value) =>
                setIssueVisibilityReasons((current) => ({
                  ...current,
                  [slug]: value,
                }))
              }
              onPolicyDraftChange={updateIssuePolicyDraft}
              onPolicyReasonChange={(slug, value) =>
                setIssuePolicyReasons((current) => ({
                  ...current,
                  [slug]: value,
                }))
              }
              onChangePolicy={(issue) => void updateIssueRoomPolicy(issue)}
              onChangeVisibility={(issue, status) =>
                void updateIssueVisibility(issue, status)
              }
              onPrevious={() =>
                void refreshIssueRooms(Math.max(0, issuePage.offset - issuePage.limit))
              }
              onNext={() => void refreshIssueRooms(issuePage.offset + issuePage.limit)}
            />

            <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Help offers</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Review people who raised their hand for legal, media, expert, or volunteer slots.
                  </p>
                </div>
                {isLoadingHelpApplications ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 p-3">
                {isLoadingHelpApplications ? (
                  <div className="space-y-2">
                    <div className="h-28 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                    <div className="h-28 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                  </div>
                ) : null}

                {!isLoadingHelpApplications && helpApplications.length === 0 ? (
                  <div className="rounded-lg bg-background/65 p-5 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                    No help offers are waiting for review.
                  </div>
                ) : null}

                {helpApplications.map((application) => (
                  <HelpApplicationReviewCard
                    key={application.id}
                    actionId={helpApplicationActionId}
                    application={application}
                    onReview={(status) =>
                      void reviewHelpApplication(application.id, status)
                    }
                  />
                ))}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
                <span className="font-medium">
                  Showing {helpApplicationPageStart}-{helpApplicationPageEnd} of {helpApplicationPage.total}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoPreviousHelpApplications || isLoadingHelpApplications}
                    onClick={() =>
                      void refreshHelpApplicationQueue(
                        Math.max(
                          0,
                          helpApplicationPage.offset - helpApplicationPage.limit,
                        ),
                      )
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
                    disabled={!canGoNextHelpApplications || isLoadingHelpApplications}
                    onClick={() =>
                      void refreshHelpApplicationQueue(
                        helpApplicationPage.offset + helpApplicationPage.limit,
                      )
                    }
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    Next
                    <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </section>

            <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Discussion safety</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Comments publish immediately. Review any legacy pending comments or unsafe discussion that needs action.
                  </p>
                </div>
                {isLoadingComments ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 p-3">
                {isLoadingComments ? (
                  <div className="space-y-2">
                    <div className="h-24 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                    <div className="h-24 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                  </div>
                ) : null}

                {!isLoadingComments && comments.length === 0 ? (
                  <div className="rounded-lg bg-background/65 p-5 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                    No discussion comments need moderator action.
                  </div>
                ) : null}

                {comments.map((comment) => (
                  <CommentReviewCard
                    key={comment.id}
                    actionId={commentActionId}
                    comment={comment}
                    reviewReason={commentReviewReasons[comment.id] ?? ""}
                    onReasonChange={(value) =>
                      setCommentReviewReasons((current) => ({
                        ...current,
                        [comment.id]: value,
                      }))
                    }
                    onReview={(status) => void reviewComment(comment.id, status)}
                  />
                ))}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
                <span className="font-medium">
                  Showing {commentPageStart}-{commentPageEnd} of {commentPage.total}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoPreviousComments || isLoadingComments}
                    onClick={() =>
                      void refreshCommentQueue(Math.max(0, commentPage.offset - commentPage.limit))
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
                    disabled={!canGoNextComments || isLoadingComments}
                    onClick={() => void refreshCommentQueue(commentPage.offset + commentPage.limit)}
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    Next
                    <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </section>

            <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Pending challenges</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Review fake, duplicate, location, and wording challenges before they become public.
                  </p>
                </div>
                {isLoadingChallenges ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon icon="material-symbols:progress-activity" className="size-4 animate-spin text-brand" aria-hidden="true" />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 p-3">
                {isLoadingChallenges ? (
                  <div className="space-y-2">
                    <div className="h-28 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                    <div className="h-28 animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8" />
                  </div>
                ) : null}

                {!isLoadingChallenges && challenges.length === 0 ? (
                  <div className="rounded-lg bg-background/65 p-5 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                    No issue challenges are waiting for review.
                  </div>
                ) : null}

                {challenges.map((challenge) => (
                  <ChallengeReviewCard
                    key={challenge.id}
                    actionId={challengeActionId}
                    challenge={challenge}
                    reviewReason={challengeReviewReasons[challenge.id] ?? ""}
                    onReasonChange={(value) =>
                      setChallengeReviewReasons((current) => ({
                        ...current,
                        [challenge.id]: value,
                      }))
                    }
                    onReview={(status) => void reviewChallenge(challenge.id, status)}
                  />
                ))}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
                <span className="font-medium">
                  Showing {challengePageStart}-{challengePageEnd} of {challengePage.total}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoPreviousChallenges || isLoadingChallenges}
                    onClick={() =>
                      void refreshChallengeQueue(
                        Math.max(0, challengePage.offset - challengePage.limit),
                      )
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
                    disabled={!canGoNextChallenges || isLoadingChallenges}
                    onClick={() => void refreshChallengeQueue(challengePage.offset + challengePage.limit)}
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

function ReportedContentSection({
  actionId,
  canGoNext,
  canGoPrevious,
  isLoading,
  pageEnd,
  pageLimit,
  pageStart,
  pageTotal,
  reasonByReportId,
  reports,
  statusFilter,
  targetFilter,
  onNext,
  onPageLimitChange,
  onPrevious,
  onReasonChange,
  onReview,
  onStatusFilterChange,
  onTargetFilterChange,
}: {
  actionId: string | null;
  canGoNext: boolean;
  canGoPrevious: boolean;
  isLoading: boolean;
  pageEnd: number;
  pageLimit: number;
  pageStart: number;
  pageTotal: number;
  reasonByReportId: Record<string, string>;
  reports: IssueContentReport[];
  statusFilter: IssueContentReportStatus;
  targetFilter: IssueContentReportTargetType | "all";
  onNext: () => void;
  onPageLimitChange: (value: number) => void;
  onPrevious: () => void;
  onReasonChange: (reportId: string, value: string) => void;
  onReview: (
    report: IssueContentReport,
    status: Exclude<IssueContentReportStatus, "pending_review">,
  ) => void;
  onStatusFilterChange: (value: IssueContentReportStatus) => void;
  onTargetFilterChange: (value: IssueContentReportTargetType | "all") => void;
}) {
  return (
    <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
        <div>
          <h2 className="text-sm font-bold">Reported content</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Review public reports for issue rooms, comments, and clips.
          </p>
        </div>
        {isLoading ? (
          <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
            <Icon
              icon="material-symbols:progress-activity"
              className="size-4 animate-spin text-brand"
              aria-hidden="true"
            />
            Loading
          </span>
        ) : null}
      </div>

      <div className="grid gap-3 border-b border-border/25 p-3 dark:border-white/8 md:grid-cols-[12rem_12rem_8rem]">
        <label>
          <span className="sr-only">Report status filter</span>
          <select
            value={statusFilter}
            onChange={(event) =>
              onStatusFilterChange(event.target.value as IssueContentReportStatus)
            }
            className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
          >
            {contentReportStatusFilters.map((filter) => (
              <option key={filter.value} value={filter.value}>
                {filter.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Reported content type filter</span>
          <select
            value={targetFilter}
            onChange={(event) =>
              onTargetFilterChange(
                event.target.value as IssueContentReportTargetType | "all",
              )
            }
            className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
          >
            {contentReportTargetFilters.map((filter) => (
              <option key={filter.value} value={filter.value}>
                {filter.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Report page size</span>
          <select
            value={pageLimit}
            onChange={(event) => onPageLimitChange(Number(event.target.value))}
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

      <div className="overflow-x-auto">
        <table className="w-full min-w-[72rem] text-left">
          <thead className="border-b border-border/25 text-[11px] font-bold uppercase tracking-[0.12em] text-muted-foreground dark:border-white/8">
            <tr>
              <th className="px-4 py-3">Reported content</th>
              <th className="px-4 py-3">Reason</th>
              <th className="px-4 py-3">Reporter</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border/20 dark:divide-white/8">
            {isLoading ? <TableBodySkeleton columns={5} rows={4} /> : null}

            {!isLoading && reports.length === 0 ? (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-8 text-center text-sm font-medium text-muted-foreground"
                >
                  No reports match this view.
                </td>
              </tr>
            ) : null}

            {!isLoading
              ? reports.map((report) => {
                  const isActing = actionId === report.id;
                  const targetActionLabel =
                    report.target_type === "video_update" &&
                    report.target_status === "hidden"
                      ? "Restore clip"
                      : "Hide target";
                  const targetActionIcon =
                    report.target_type === "video_update" &&
                    report.target_status === "hidden"
                      ? "material-symbols:visibility-rounded"
                      : "material-symbols:visibility-off-rounded";
                  return (
                    <tr key={`${report.target_type}-${report.id}`} className="align-top">
                      <td className="max-w-[28rem] px-4 py-3">
                        <div className="flex min-w-0 items-start gap-2">
                          <Icon
                            icon={contentReportIcon(report.target_type)}
                            className="mt-0.5 size-4 shrink-0 text-brand"
                            aria-hidden="true"
                          />
                          <div className="min-w-0">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-brand">
                                {contentReportTargetLabel(report.target_type)}
                              </span>
                              <span className="text-[11px] font-semibold text-muted-foreground">
                                {formatDate(report.created_at)}
                              </span>
                            </div>
                            <Link
                              href={contentReportHref(report)}
                              className="mt-2 block line-clamp-2 text-sm font-bold leading-5 hover:text-brand"
                            >
                              {report.target_title || report.issue_title}
                            </Link>
                            <p className="mt-1 line-clamp-2 text-xs leading-5 text-muted-foreground">
                              {report.target_excerpt || report.issue_title}
                            </p>
                            <ReportSafetyFrames report={report} />
                          </div>
                        </div>
                      </td>
                      <td className="max-w-[20rem] px-4 py-3">
                        <p className="text-xs font-bold text-foreground">
                          {contentReportReasonLabel(report.reason)}
                        </p>
                        {report.message ? (
                          <p className="mt-1 line-clamp-3 text-xs leading-5 text-muted-foreground">
                            {report.message}
                          </p>
                        ) : (
                          <p className="mt-1 text-xs text-muted-foreground">
                            No extra note.
                          </p>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs font-semibold text-muted-foreground">
                        <div className="grid gap-1">
                          <span className="font-bold text-foreground">
                            {report.reporter_display_name}
                          </span>
                          {report.reporter_email ? <span>{report.reporter_email}</span> : null}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <ContentReportStatusBadge status={report.status} />
                        <p className="mt-2 text-xs font-semibold text-muted-foreground">
                          Target: {report.target_status}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="grid justify-end gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="secondary"
                            className="h-8 cursor-pointer whitespace-nowrap text-xs"
                            asChild
                          >
                            <Link href={contentReportHref(report)}>
                              <Icon icon="material-symbols:open-in-new-rounded" className="size-4" aria-hidden="true" />
                              Open
                            </Link>
                          </Button>
                          {report.status === "pending_review" ? (
                            <>
                              <textarea
                                value={reasonByReportId[report.id] ?? ""}
                                onChange={(event) =>
                                  onReasonChange(report.id, event.target.value)
                                }
                                rows={2}
                                placeholder="Reason for dismissing, hiding, or restoring"
                                className="w-72 resize-none rounded-lg bg-background px-3 py-2 text-xs leading-5 outline-none ring-1 ring-border/30 focus:ring-brand"
                              />
                              <Button
                                type="button"
                                size="sm"
                                variant="secondary"
                                disabled={isActing}
                                onClick={() => onReview(report, "dismissed")}
                                className="h-8 cursor-pointer whitespace-nowrap text-xs disabled:cursor-not-allowed"
                              >
                                Dismiss
                              </Button>
                              <Button
                                type="button"
                                size="sm"
                                disabled={isActing}
                                onClick={() => onReview(report, "actioned")}
                                className={cn(
                                  "h-8 cursor-pointer whitespace-nowrap text-xs disabled:cursor-not-allowed",
                                  targetActionLabel === "Restore clip"
                                    ? "bg-brand text-primary-foreground hover:bg-brand/90"
                                    : "bg-destructive text-destructive-foreground hover:bg-destructive/90",
                                )}
                              >
                                {isActing ? (
                                  <Icon
                                    icon="material-symbols:progress-activity"
                                    className="size-4 animate-spin"
                                    aria-hidden="true"
                                  />
                                ) : (
                                  <Icon
                                    icon={targetActionIcon}
                                    className="size-4"
                                    aria-hidden="true"
                                  />
                                )}
                                {targetActionLabel}
                              </Button>
                            </>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })
              : null}
          </tbody>
        </table>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
        <span className="font-medium">
          Showing {pageStart}-{pageEnd} of {pageTotal}
        </span>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!canGoPrevious || isLoading}
            onClick={onPrevious}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:chevron-left-rounded" className="size-4" aria-hidden="true" />
            Previous
          </Button>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!canGoNext || isLoading}
            onClick={onNext}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            Next
            <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </div>
    </section>
  );
}

function PublicIssueRoomsSection({
  actionSlug,
  isExpanded,
  policyActionSlug,
  canGoNext,
  canGoPrevious,
  issues,
  isLoading,
  pageEnd,
  pageLimit,
  pageStart,
  pageTotal,
  policyDrafts,
  policyReasonBySlug,
  reasonBySlug,
  search,
  statusFilter,
  onChangePolicy,
  onChangeVisibility,
  onExpandedChange,
  onNext,
  onPageLimitChange,
  onPolicyDraftChange,
  onPolicyReasonChange,
  onPrevious,
  onReasonChange,
  onSearchChange,
  onStatusFilterChange,
}: {
  actionSlug: string | null;
  isExpanded: boolean;
  policyActionSlug: string | null;
  canGoNext: boolean;
  canGoPrevious: boolean;
  issues: Issue[];
  isLoading: boolean;
  pageEnd: number;
  pageLimit: number;
  pageStart: number;
  pageTotal: number;
  policyDrafts: Record<string, IssueRoomPolicyDraft>;
  policyReasonBySlug: Record<string, string>;
  reasonBySlug: Record<string, string>;
  search: string;
  statusFilter: (typeof issueStatusFilters)[number]["value"];
  onChangePolicy: (issue: Issue) => void;
  onChangeVisibility: (issue: Issue, status: "open" | "archived") => void;
  onExpandedChange: (value: boolean) => void;
  onNext: () => void;
  onPageLimitChange: (value: number) => void;
  onPolicyDraftChange: (
    issue: Issue,
    patch: Partial<IssueRoomPolicyDraft>,
  ) => void;
  onPolicyReasonChange: (slug: string, value: string) => void;
  onPrevious: () => void;
  onReasonChange: (slug: string, value: string) => void;
  onSearchChange: (value: string) => void;
  onStatusFilterChange: (
    value: (typeof issueStatusFilters)[number]["value"],
  ) => void;
}) {
  const [expandedIssueSlugs, setExpandedIssueSlugs] = useState<Set<string>>(
    () => new Set(),
  );

  function toggleIssueRow(slug: string) {
    setExpandedIssueSlugs((current) => {
      const next = new Set(current);
      if (next.has(slug)) {
        next.delete(slug);
      } else {
        next.add(slug);
      }
      return next;
    });
  }

  return (
    <>
      {isExpanded ? (
        <div
          className="fixed inset-0 z-40 bg-background/72 backdrop-blur-sm"
          aria-hidden="true"
          onClick={() => onExpandedChange(false)}
        />
      ) : null}
      <section
        role={isExpanded ? "dialog" : undefined}
        aria-modal={isExpanded ? "true" : undefined}
        aria-label={isExpanded ? "Expanded public issue rooms workspace" : undefined}
        className={
          isExpanded
            ? "fixed inset-3 z-50 flex flex-col overflow-hidden rounded-xl bg-background shadow-2xl ring-1 ring-border/35 dark:ring-white/10 sm:inset-5"
            : "overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8"
        }
      >
      {isExpanded ? (
        <div className="flex items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand">
              Expanded rooms
            </p>
            <h2 className="text-sm font-bold">Public issue room controls</h2>
          </div>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            onClick={() => onExpandedChange(false)}
          >
            <Icon icon="material-symbols:close-fullscreen-rounded" className="size-4" aria-hidden="true" />
            Close
          </Button>
        </div>
      ) : null}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
        <div>
          <h2 className="text-sm font-bold">Public issue rooms</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Staff can find any issue room, hide it from public surfaces, or restore it.
          </p>
        </div>
        {isLoading ? (
          <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
            <Icon
              icon="material-symbols:progress-activity"
              className="size-4 animate-spin text-brand"
              aria-hidden="true"
            />
            Loading
          </span>
        ) : null}
        {!isExpanded ? (
          <Button
            type="button"
            size="sm"
            variant="secondary"
            onClick={() => onExpandedChange(true)}
          >
            <Icon icon="material-symbols:open-in-full-rounded" className="size-4" aria-hidden="true" />
            Expand
          </Button>
        ) : null}
      </div>

      <div className="flex flex-wrap gap-3 border-b border-border/25 p-3 dark:border-white/8">
        <label className="relative min-w-[14rem] flex-1">
          <span className="sr-only">Search public issue rooms</span>
          <Icon
            icon="material-symbols:search-rounded"
            className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden="true"
          />
          <input
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search title, place, topic, or facts"
            className="h-10 w-full rounded-lg bg-background pl-9 pr-3 text-sm outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand"
          />
        </label>
        <label className="min-w-[10rem] flex-1 sm:flex-none">
          <span className="sr-only">Issue status filter</span>
          <select
            value={statusFilter}
            onChange={(event) =>
              onStatusFilterChange(
                event.target.value as (typeof issueStatusFilters)[number]["value"],
              )
            }
            className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
          >
            {issueStatusFilters.map((filter) => (
              <option key={filter.value} value={filter.value}>
                {filter.label}
              </option>
            ))}
          </select>
        </label>
        <label className="min-w-[8rem] flex-1 sm:flex-none">
          <span className="sr-only">Issue page size</span>
          <select
            value={pageLimit}
            onChange={(event) => onPageLimitChange(Number(event.target.value))}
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

      <div
        className={cn(
          "grid gap-3 p-3",
          isExpanded && "min-h-0 flex-1 overflow-y-auto",
        )}
      >
        {isLoading
          ? Array.from({ length: 4 }).map((_, index) => (
              <div
                key={`issue-room-skeleton-${index}`}
                className="h-44 animate-pulse rounded-xl bg-background/60 ring-1 ring-border/20 dark:ring-white/8"
              />
            ))
          : null}

        {!isLoading && issues.length === 0 ? (
          <div className="rounded-xl bg-background/70 px-4 py-8 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            No issue rooms match this view.
          </div>
        ) : null}

        {!isLoading
          ? issues.map((issue) => {
              const policyDraft = policyDrafts[issue.slug] ?? {
                ownership_mode: issue.ownership_mode,
                comments_policy: issue.comments_policy,
                evidence_policy: issue.evidence_policy,
                clips_policy: issue.clips_policy,
                creator_identity_policy: issue.creator_identity_policy,
              };

              return (
                <IssueRoomModerationCard
                  key={issue.id}
                  actionSlug={actionSlug}
                  isExpandedWorkspace={isExpanded}
                  isRowOpen={expandedIssueSlugs.has(issue.slug)}
                  issue={issue}
                  policyActionSlug={policyActionSlug}
                  policyDraft={policyDraft}
                  policyReason={policyReasonBySlug[issue.slug] ?? ""}
                  reason={reasonBySlug[issue.slug] ?? ""}
                  onChangePolicy={onChangePolicy}
                  onChangeVisibility={onChangeVisibility}
                  onPolicyDraftChange={onPolicyDraftChange}
                  onPolicyReasonChange={onPolicyReasonChange}
                  onReasonChange={onReasonChange}
                  onToggleRow={() => toggleIssueRow(issue.slug)}
                />
              );
            })
          : null}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
        <span className="font-medium">
          Showing {pageStart}-{pageEnd} of {pageTotal}
        </span>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!canGoPrevious || isLoading}
            onClick={onPrevious}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:chevron-left-rounded" className="size-4" aria-hidden="true" />
            Previous
          </Button>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={!canGoNext || isLoading}
            onClick={onNext}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            Next
            <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </div>
      </section>
    </>
  );
}

function IssueRoomModerationCard({
  actionSlug,
  isExpandedWorkspace,
  isRowOpen,
  issue,
  policyActionSlug,
  policyDraft,
  policyReason,
  reason,
  onChangePolicy,
  onChangeVisibility,
  onPolicyDraftChange,
  onPolicyReasonChange,
  onReasonChange,
  onToggleRow,
}: {
  actionSlug: string | null;
  isExpandedWorkspace: boolean;
  isRowOpen: boolean;
  issue: Issue;
  policyActionSlug: string | null;
  policyDraft: IssueRoomPolicyDraft;
  policyReason: string;
  reason: string;
  onChangePolicy: (issue: Issue) => void;
  onChangeVisibility: (issue: Issue, status: "open" | "archived") => void;
  onPolicyDraftChange: (
    issue: Issue,
    patch: Partial<IssueRoomPolicyDraft>,
  ) => void;
  onPolicyReasonChange: (slug: string, value: string) => void;
  onReasonChange: (slug: string, value: string) => void;
  onToggleRow: () => void;
}) {
  const isActing = actionSlug === issue.slug;
  const isPolicySaving = policyActionSlug === issue.slug;
  const nextStatus = issue.status === "archived" ? "open" : "archived";

  return (
    <article
      className={cn(
        "rounded-xl bg-background/72 ring-1 ring-border/20 dark:ring-white/8",
        isExpandedWorkspace ? "p-3" : "p-4",
      )}
    >
      <div className="grid gap-3">
        <div className="min-w-0">
          <div className="flex min-w-0 items-start gap-2">
            <Icon
              icon="material-symbols:shield-outline-rounded"
              className="mt-0.5 size-4 shrink-0 text-brand"
              aria-hidden="true"
            />
            <div className="min-w-0 flex-1">
              <button
                type="button"
                onClick={onToggleRow}
                className="block max-w-full text-left text-sm font-bold leading-5 transition hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                aria-expanded={isRowOpen}
              >
                {issue.title}
              </button>
              <p className="mt-1 line-clamp-2 text-xs leading-5 text-muted-foreground">
                {issue.location} · {issue.topic}
              </p>
            </div>
          </div>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
          <div className="flex min-w-0 flex-wrap items-center gap-2">
            <IssueStatusBadge status={issue.status} />
            <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-bold text-brand">
              {issueOwnershipLabel(issue.ownership_mode)}
            </span>
            <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
              {issue.evidence_count} evidence
            </span>
            <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
              {issue.comment_count} comments
            </span>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={onToggleRow}
              className="h-8 cursor-pointer text-xs"
              aria-expanded={isRowOpen}
            >
              <Icon
                icon={
                  isRowOpen
                    ? "material-symbols:keyboard-arrow-up-rounded"
                    : "material-symbols:keyboard-arrow-down-rounded"
                }
                className="size-4"
                aria-hidden="true"
              />
              {isRowOpen ? "Collapse" : "Expand"}
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="h-8 px-2.5 text-xs font-bold text-muted-foreground hover:text-brand"
              asChild
            >
              <Link href={`/issues/${issue.slug}`}>
                Open room
                <Icon icon="material-symbols:open-in-new-rounded" className="size-3.5" aria-hidden="true" />
              </Link>
            </Button>
          </div>
        </div>
      </div>

      {!isRowOpen ? null : (
      <div
        className={cn(
          "mt-4 grid min-w-0 gap-3",
          isExpandedWorkspace && "xl:grid-cols-[minmax(28rem,1fr)_18rem]",
        )}
      >
        <div className="min-w-0 rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-[11px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                Room policy
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Control ownership, comments, evidence, clips, and creator visibility.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5 text-[11px] font-bold">
              <span className="rounded-full bg-muted px-2 py-1 text-muted-foreground">
                {roomPolicyLabel(issue.comments_policy)}
              </span>
              <span className="rounded-full bg-muted px-2 py-1 text-muted-foreground">
                Clips: {roomPolicyLabel(issue.clips_policy)}
              </span>
            </div>
          </div>

          <div className="grid min-w-0 gap-2 sm:grid-cols-2">
            <label className="grid min-w-0 gap-1">
              <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Ownership
              </span>
              <select
                value={policyDraft.ownership_mode}
                onChange={(event) =>
                  onPolicyDraftChange(issue, {
                    ownership_mode: event.target.value as IssueOwnershipMode,
                  })
                }
                className="h-9 w-full min-w-0 rounded-lg bg-background px-2 text-xs font-semibold outline-none ring-1 ring-border/30 focus:ring-brand"
              >
                {issueOwnershipOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>
            <PolicySelect
              label="Comments"
              value={policyDraft.comments_policy}
              options={commentPolicyOptions}
              onChange={(value) =>
                onPolicyDraftChange(issue, {
                  comments_policy: value as IssueCommentPolicy,
                })
              }
            />
            <PolicySelect
              label="Evidence"
              value={policyDraft.evidence_policy}
              options={evidencePolicyOptions}
              onChange={(value) =>
                onPolicyDraftChange(issue, {
                  evidence_policy: value as IssueEvidencePolicy,
                })
              }
            />
            <PolicySelect
              label="Clips"
              value={policyDraft.clips_policy}
              options={clipPolicyOptions}
              onChange={(value) =>
                onPolicyDraftChange(issue, {
                  clips_policy: value as IssueClipPolicy,
                })
              }
            />
            <div className="min-w-0 xl:col-span-2">
              <PolicySelect
                label="Creator identity"
                value={policyDraft.creator_identity_policy}
                options={creatorIdentityPolicyOptions}
                onChange={(value) =>
                  onPolicyDraftChange(issue, {
                    creator_identity_policy: value as IssueCreatorIdentityPolicy,
                  })
                }
              />
            </div>
          </div>

          <div className="mt-3 grid min-w-0 gap-2 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
            <label className="grid min-w-0 gap-1">
              <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Policy change reason
              </span>
              <textarea
                value={policyReason}
                onChange={(event) =>
                  onPolicyReasonChange(issue.slug, event.target.value)
                }
                rows={2}
                placeholder="Reason for changing ownership or contribution rules"
                className="w-full resize-none rounded-lg bg-background px-3 py-2 text-xs leading-5 outline-none ring-1 ring-border/30 focus:ring-brand"
              />
            </label>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              disabled={isPolicySaving}
              onClick={() => onChangePolicy(issue)}
              className="h-9 cursor-pointer text-xs disabled:cursor-not-allowed"
            >
              <Icon
                icon={
                  isPolicySaving
                    ? "material-symbols:progress-activity"
                    : "material-symbols:admin-panel-settings-outline-rounded"
                }
                className={cn("size-4", isPolicySaving && "animate-spin")}
                aria-hidden="true"
              />
              Save policy
            </Button>
          </div>
        </div>

        <aside className="grid min-w-0 gap-3">
          <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-[11px] font-black uppercase tracking-[0.14em] text-muted-foreground">
              Room signals
            </p>
            <div className="mt-3 grid grid-cols-3 gap-2 text-center">
              <IssueRoomSignalStat label="Evidence" value={issue.evidence_count} />
              <IssueRoomSignalStat label="Comments" value={issue.comment_count} />
              <IssueRoomSignalStat label="Watching" value={issue.watcher_count} />
            </div>
          </div>

          <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-[11px] font-black uppercase tracking-[0.14em] text-muted-foreground">
              Visibility
            </p>
            <textarea
              value={reason}
              onChange={(event) => onReasonChange(issue.slug, event.target.value)}
              rows={3}
              placeholder={
                issue.status === "archived"
                  ? "Reason for restoring public visibility"
                  : "Reason for hiding from public view"
              }
              className="mt-3 w-full resize-none rounded-lg bg-background px-3 py-2 text-xs leading-5 outline-none ring-1 ring-border/30 focus:ring-brand"
            />
            <Button
              type="button"
              size="sm"
              variant={issue.status === "archived" ? "default" : "secondary"}
              disabled={isActing}
              onClick={() => onChangeVisibility(issue, nextStatus)}
              className={`mt-2 h-9 w-full cursor-pointer whitespace-nowrap text-xs disabled:cursor-not-allowed ${
                issue.status === "archived"
                  ? "bg-brand text-primary-foreground hover:bg-brand/90"
                  : "text-destructive hover:bg-destructive/10 hover:text-destructive"
              }`}
            >
              <Icon
                icon={
                  isActing
                    ? "material-symbols:progress-activity"
                    : issue.status === "archived"
                      ? "material-symbols:visibility-rounded"
                      : "material-symbols:visibility-off-rounded"
                }
                className={cn("size-4", isActing && "animate-spin")}
                aria-hidden="true"
              />
              {issue.status === "archived" ? "Restore public room" : "Hide public room"}
            </Button>
          </div>
        </aside>
      </div>
      )}
    </article>
  );
}

function IssueRoomSignalStat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg bg-background/70 px-2 py-2 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-sm font-black">{value}</p>
      <p className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
        {label}
      </p>
    </div>
  );
}

function PolicySelect({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: Array<{ value: string; label: string }>;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="grid min-w-0 gap-1">
      <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
        {label}
      </span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-9 w-full min-w-0 rounded-lg bg-background px-2 text-xs font-semibold outline-none ring-1 ring-border/30 focus:ring-brand"
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function IssueStatusBadge({ status }: { status: Issue["status"] }) {
  const label = status === "archived" ? "Hidden" : status === "open" ? "Public" : "Resolved";
  const className =
    status === "archived"
      ? "bg-destructive/10 text-destructive"
      : status === "open"
        ? "bg-brand/10 text-brand"
        : "bg-muted text-muted-foreground";
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${className}`}>
      {label}
    </span>
  );
}

function ContentReportStatusBadge({ status }: { status: IssueContentReportStatus }) {
  const label =
    status === "pending_review"
      ? "Pending"
      : status === "actioned"
        ? "Actioned"
        : "Dismissed";
  const className =
    status === "pending_review"
      ? "bg-amber-500/10 text-amber-700 dark:text-amber-300"
      : status === "actioned"
        ? "bg-brand/10 text-brand"
        : "bg-muted text-muted-foreground";
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-bold ${className}`}>
      {label}
    </span>
  );
}

function contentReportTargetLabel(targetType: IssueContentReportTargetType) {
  if (targetType === "video_update") return "Clip";
  if (targetType === "comment") return "Comment";
  return "Issue room";
}

function contentReportIcon(targetType: IssueContentReportTargetType) {
  if (targetType === "video_update") return "material-symbols:movie-outline-rounded";
  if (targetType === "comment") return "material-symbols:forum-outline-rounded";
  return "material-symbols:shield-outline-rounded";
}

function contentReportHref(report: IssueContentReport) {
  if (report.target_type === "comment") return `/issues/${report.issue_slug}#discussion`;
  if (report.target_type === "video_update") return `/issues/${report.issue_slug}#clips`;
  return `/issues/${report.issue_slug}`;
}

function ReportSafetyFrames({ report }: { report: IssueContentReport }) {
  const safetyFrameUrls = report.safety_frame_urls ?? [];
  if (report.target_type !== "video_update" || safetyFrameUrls.length === 0) {
    return null;
  }

  return (
    <div className="mt-3">
      <div className="mb-1.5 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-[0.1em] text-muted-foreground">
        <Icon
          icon="material-symbols:frame-inspect-rounded"
          className="size-3.5 text-brand"
          aria-hidden="true"
        />
        Safety frames
      </div>
      <div className="flex max-w-[24rem] gap-1.5 overflow-x-auto pb-1">
        {safetyFrameUrls.map((url, index) => (
          <a
            key={`${report.id}-safety-frame-${index}`}
            href={url}
            target="_blank"
            rel="noreferrer"
            className="group relative block h-16 w-24 shrink-0 overflow-hidden rounded-md bg-background ring-1 ring-border/35 transition hover:ring-brand/60 dark:ring-white/10"
            aria-label={`Open safety frame ${index + 1}`}
          >
            <img
              src={url}
              alt=""
              className="h-full w-full object-cover transition group-hover:scale-105"
              loading="lazy"
            />
            <span className="absolute bottom-1 left-1 rounded bg-background/80 px-1.5 py-0.5 text-[10px] font-bold text-foreground backdrop-blur">
              {index + 1}
            </span>
          </a>
        ))}
      </div>
    </div>
  );
}

function contentReportReasonLabel(reason: IssueContentReport["reason"]) {
  const labels = {
    false_or_misleading: "False or misleading",
    wrong_issue: "Wrong issue",
    sensitive_or_private: "Private or sensitive",
    harassment_or_abuse: "Harassment or abuse",
    spam: "Spam",
    other: "Other",
  } satisfies Record<IssueContentReport["reason"], string>;
  return labels[reason];
}

function StatusPanel({ icon, title }: { icon: string; title: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl bg-muted/20 p-4 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-5 text-brand" aria-hidden="true" />
      {title}
    </div>
  );
}

function MetricCell({ label, value }: { label: string; value: number }) {
  return (
    <div className="min-w-20 border-r border-border/20 px-3 py-2 last:border-r-0 dark:border-white/8">
      <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
        {label}
      </p>
      <p className="mt-0.5 text-sm font-black">{value}</p>
    </div>
  );
}

function RequestQueueCard({
  request,
  isSelected,
  reviewerName,
  onSelect,
}: {
  request: IssueRequest;
  isSelected: boolean;
  reviewerName: string;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={`block w-full rounded-lg p-3 text-left ring-1 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand ${
        isSelected
          ? "bg-brand/10 ring-brand/35"
          : "bg-background/65 ring-border/20 hover:bg-background dark:ring-white/8"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-brand">
              {request.topic}
            </span>
            {request.pending_urgency_level ?? request.urgency_level ? (
              <span className="rounded-full bg-destructive/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-destructive">
                {urgencyLabel(request.pending_urgency_level ?? request.urgency_level)}
              </span>
            ) : null}
            {request.pending_update_created_at ? (
              <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-amber-700 dark:text-amber-300">
                Pending edit
              </span>
            ) : null}
          </div>
          <h3 className="mt-2 line-clamp-2 text-sm font-bold leading-5">
            {request.pending_title ?? request.title}
          </h3>
        </div>
        <Icon
          icon={isSelected ? "material-symbols:radio-button-checked" : "material-symbols:radio-button-unchecked"}
          className="mt-1 size-4 shrink-0 text-brand"
          aria-hidden="true"
        />
      </div>
      <p className="mt-2 line-clamp-2 text-xs leading-5 text-muted-foreground">
        {request.pending_short_summary ??
          request.short_summary ??
          request.pending_description ??
          request.description}
      </p>
      <div className="mt-3 grid gap-1.5 text-[11px] font-semibold text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
          <span className="line-clamp-1">{request.pending_location ?? request.location}</span>
        </span>
        <span className="flex items-center gap-1.5">
          <Icon icon="material-symbols:person-check-rounded" className="size-3.5 text-brand" aria-hidden="true" />
          <span className="line-clamp-1">{reviewerName}</span>
        </span>
        <span className="flex items-center justify-between gap-2">
          <DuplicateBadge status={request.duplicate_check_status} />
          <span>{formatDate(request.created_at)}</span>
        </span>
      </div>
    </button>
  );
}

function IssueReviewPanel({
  actionId,
  approvedHelpTypes,
  attachmentSummary,
  assignmentActionId,
  canAssign,
  canDelete,
  deleteActionId,
  isExpanded,
  isLoadingReviewers,
  request,
  reviewerById,
  reviewers,
  reviewReason,
  onAssign,
  onApprovedHelpTypesChange,
  onAttachmentSummaryChange,
  onDelete,
  onReasonChange,
  onReview,
  onEvidenceReviewed,
}: {
  actionId: string | null;
  approvedHelpTypes: string[];
  attachmentSummary?: IssueAttachmentSummary;
  assignmentActionId: string | null;
  canAssign: boolean;
  canDelete: boolean;
  deleteActionId: string | null;
  isExpanded: boolean;
  isLoadingReviewers: boolean;
  request: IssueRequest | null;
  reviewerById: Map<string, IssueRequestReviewer>;
  reviewers: IssueRequestReviewer[];
  reviewReason: string;
  onAssign: (assignedReviewerUserId: string | null) => void;
  onApprovedHelpTypesChange: (values: string[]) => void;
  onAttachmentSummaryChange: (summary: IssueAttachmentSummary) => void;
  onDelete: () => void;
  onReasonChange: (value: string) => void;
  onReview: (status: "approved" | "rejected") => void;
  onEvidenceReviewed: () => void;
}) {
  if (!request) {
    return (
      <section className="min-h-0 overflow-y-auto p-4">
        <StatusPanel
          icon="material-symbols:task-alt-rounded"
          title="Select a request to review."
        />
      </section>
    );
  }

  const isActing = actionId === request.id;
  const isAssigning = assignmentActionId === request.id;
  const isDeleting = deleteActionId === request.id;
  const assignedReviewer = request.assigned_reviewer_user_id
    ? reviewerById.get(request.assigned_reviewer_user_id)
    : null;
  const requestedHelpTypes = helpTypesForReview(request);
  const requiresInitialEvidence = request.status !== "approved";
  const reviewableImageCount = attachmentSummary?.reviewableImages ?? 0;
  const isEvidenceReady =
    !requiresInitialEvidence || (attachmentSummary !== undefined && reviewableImageCount >= 2);
  const approveDisabled = isActing || !isEvidenceReady;

  return (
    <section className="min-h-0 overflow-y-auto bg-background/45 p-4">
      <div className="space-y-4">
        <div className="rounded-xl bg-background/70 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
              {request.pending_topic ?? request.topic}
            </span>
            <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold text-muted-foreground">
              {request.pending_scope ?? request.scope}
            </span>
            <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
              {roomTypeLabel(request.pending_room_type ?? request.room_type)}
            </span>
            {roomIntentLabel(request.pending_room_intent ?? request.room_intent) ? (
              <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold text-muted-foreground">
                {roomIntentLabel(request.pending_room_intent ?? request.room_intent)}
              </span>
            ) : null}
            {request.pending_issue_type ?? request.issue_type ? (
              <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold text-muted-foreground">
                {issueTypeLabel(request.pending_issue_type ?? request.issue_type)}
              </span>
            ) : null}
            {request.pending_urgency_level ?? request.urgency_level ? (
              <span className="rounded-full bg-destructive/10 px-2 py-1 text-[11px] font-bold text-destructive">
                {urgencyLabel(request.pending_urgency_level ?? request.urgency_level)}
              </span>
            ) : null}
            <DuplicateBadge status={request.duplicate_check_status} />
            {request.pending_update_created_at ? (
              <span className="rounded-full bg-amber-500/10 px-2 py-1 text-[11px] font-bold text-amber-700 dark:text-amber-300">
                Pending public update
              </span>
            ) : null}
          </div>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <h2 className="font-serif text-2xl font-semibold leading-tight">
                {request.pending_title ?? request.title}
              </h2>
              <p className="mt-2 max-w-4xl text-sm leading-6 text-muted-foreground">
                {request.pending_short_summary ??
                  request.short_summary ??
                  request.pending_description ??
                  request.description}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {canDelete && request.status !== "approved" ? (
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={isDeleting || isActing}
                  onClick={onDelete}
                  className="h-8 cursor-pointer px-2.5 text-xs text-destructive hover:bg-destructive/10 hover:text-destructive disabled:cursor-not-allowed"
                >
                  <Icon
                    icon={
                      isDeleting
                        ? "material-symbols:progress-activity"
                        : "material-symbols:delete-outline-rounded"
                    }
                    className={`size-4 ${isDeleting ? "animate-spin" : ""}`}
                    aria-hidden="true"
                  />
                  Delete
                </Button>
              ) : null}
              <Button size="sm" variant="secondary" asChild>
                <Link href={`/requests/${request.id}`}>
                  Open request
                  <Icon
                    icon="material-symbols:arrow-forward-rounded"
                    className="size-4"
                    aria-hidden="true"
                  />
                </Link>
              </Button>
            </div>
          </div>
        </div>

        <div
          className={
            isExpanded
              ? "grid gap-3 xl:grid-cols-[minmax(0,1fr)_18rem]"
              : "grid gap-3"
          }
        >
          <div className="space-y-3">
            {request.pending_update_created_at ? <PendingUpdateSummary request={request} /> : null}

            <div className="grid gap-3 md:grid-cols-2">
              <BriefBlock
                label="Detailed problem statement"
                value={request.pending_description ?? request.description}
              />
              <BriefBlock
                label="Why now?"
                value={request.pending_why_now ?? request.why_now}
              />
              <BriefBlock
                label="Public-interest reason"
                value={
                  request.pending_public_interest_reason ??
                  request.public_interest_reason
                }
              />
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <BriefBlock
                label="Affected groups"
                value={caseListDisplay(
                  request.pending_affected_groups ?? request.affected_groups,
                  affectedGroupLabel,
                )}
              />
              <BriefBlock
                label="Count, area, or scope affected"
                value={request.pending_affected_scope ?? request.affected_scope}
              />
              <BriefBlock
                label="Since when?"
                value={request.pending_impact_started_at ?? request.impact_started_at}
              />
              <BriefBlock
                label="Recurring"
                value={
                  request.pending_is_recurring ?? request.is_recurring ? "Yes" : "No"
                }
              />
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <BriefBlock
                label="Who should respond?"
                value={caseListDisplay(
                  request.pending_responsible_parties ??
                    request.responsible_parties,
                )}
              />
              <BriefBlock
                label="Previous complaint / reference"
                value={
                  request.pending_prior_complaint_reference ??
                  request.prior_complaint_reference
                }
              />
              <BriefBlock
                label="Official document note"
                value={
                  request.pending_official_document_note ??
                  request.official_document_note
                }
              />
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <BriefBlock
                label="Desired outcomes"
                value={caseListDisplay(
                  request.pending_desired_outcomes ?? request.desired_outcomes,
                  desiredOutcomeLabel,
                )}
              />
              <BriefBlock
                label="First public action"
                value={
                  request.pending_first_public_action ??
                  request.first_public_action
                }
              />
              <BriefBlock
                label="Source links"
                value={caseListDisplay(
                  request.pending_supporting_links ?? request.supporting_links,
                )}
              />
            </div>

            <div className="grid gap-3 md:grid-cols-3">
              <FactCard
                icon="material-symbols:location-on-rounded"
                label="Place"
                value={request.pending_location ?? request.location}
              />
              <FactCard
                icon="material-symbols:my-location-rounded"
                label="Coordinates"
                value={
                  request.latitude !== null && request.longitude !== null
                    ? `${request.latitude.toFixed(5)}, ${request.longitude.toFixed(5)}`
                    : "Not pinned"
                }
              />
              <FactCard
                icon="material-symbols:schedule-rounded"
                label="Submitted"
                value={formatDate(request.created_at)}
              />
            </div>

            {(request.pending_evidence_note ?? request.evidence_note) ? (
              <div className="rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
                <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Evidence note
                </p>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  {request.pending_evidence_note ?? request.evidence_note}
                </p>
              </div>
            ) : null}

            <HelpApprovalPanel
              approvedHelpTypes={approvedHelpTypes}
              requestedHelpTypes={requestedHelpTypes}
              onChange={onApprovedHelpTypesChange}
            />

            <IssueAttachmentList
              canReview
              issueRequestId={request.id}
              reviewReason={reviewReason}
              onSummaryChange={onAttachmentSummaryChange}
              onReviewed={onEvidenceReviewed}
            />
          </div>

          <div className="space-y-3">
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

            {requiresInitialEvidence ? (
              <div
                className={`rounded-lg p-3 text-xs font-semibold leading-5 ring-1 ${
                  isEvidenceReady
                    ? "bg-brand/10 text-brand ring-brand/20"
                    : "bg-amber-500/10 text-amber-700 ring-amber-500/20 dark:text-amber-300"
                }`}
              >
                <p className="font-bold">
                  {attachmentSummary
                    ? `${reviewableImageCount}/2 reviewable evidence images`
                    : "Checking evidence files"}
                </p>
                <p className="mt-1">
                  Videos and documents can support the case, but the MVP approval rule requires at least two image files before the issue room is published.
                </p>
              </div>
            ) : null}

            <div className="flex flex-wrap justify-end gap-2">
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={isActing}
            onClick={() => onReview("rejected")}
            className="h-9 min-w-28 cursor-pointer disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
            Reject
          </Button>
          <Button
            type="button"
            size="sm"
            className="h-9 min-w-28 cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
            disabled={approveDisabled}
            onClick={() => onReview("approved")}
          >
            <Icon icon="material-symbols:check-rounded" className="size-4" aria-hidden="true" />
            Approve
          </Button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function HelpApprovalPanel({
  approvedHelpTypes,
  requestedHelpTypes,
  onChange,
}: {
  approvedHelpTypes: string[];
  requestedHelpTypes: string[];
  onChange: (values: string[]) => void;
}) {
  const requested = requestedHelpTypes.filter(Boolean);

  function toggleHelpType(value: string) {
    if (approvedHelpTypes.includes(value)) {
      onChange(approvedHelpTypes.filter((item) => item !== value));
      return;
    }
    onChange([...approvedHelpTypes, value]);
  }

  return (
    <div className="rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Help requested
          </p>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">
            Choose which support types should be visible after approval.
          </p>
        </div>
        {requested.length ? (
          <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-bold text-brand">
            {approvedHelpTypes.length}/{requested.length} selected
          </span>
        ) : null}
      </div>

      {requested.length === 0 ? (
        <p className="mt-3 rounded-lg bg-background/70 p-3 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          No specialist, legal, media, or verification help was requested.
        </p>
      ) : (
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {requested.map((value) => {
            const option = issueHelpOptions.find((item) => item.value === value);
            const isApproved = approvedHelpTypes.includes(value);
            return (
              <label
                key={value}
                className={`flex cursor-pointer items-start gap-3 rounded-lg p-3 text-sm ring-1 transition ${
                  isApproved
                    ? "bg-brand/10 text-brand ring-brand/25"
                    : "bg-background/70 text-muted-foreground ring-border/20 hover:text-foreground dark:ring-white/8"
                }`}
              >
                <input
                  type="checkbox"
                  checked={isApproved}
                  onChange={() => toggleHelpType(value)}
                  className="mt-0.5 size-4 accent-brand"
                />
                <span className="min-w-0">
                  <span className="block font-bold text-foreground">
                    {option?.label ?? issueHelpLabel(value)}
                  </span>
                  {option?.hint ? (
                    <span className="mt-0.5 block text-xs leading-5 text-muted-foreground">
                      {option.hint}
                    </span>
                  ) : null}
                </span>
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}

function FactCard({
  icon,
  label,
  value,
}: {
  icon: string;
  label: string;
  value: string;
}) {
  return (
    <div className="min-w-0 rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        <Icon icon={icon} className="size-4 shrink-0 text-brand" aria-hidden="true" />
        {label}
      </p>
      <p className="mt-2 break-words text-sm font-semibold leading-5">{value}</p>
    </div>
  );
}

function PendingUpdateSummary({ request }: { request: IssueRequest }) {
  const rows = [
    ["Title", request.title, request.pending_title],
    ["Topic", request.topic, request.pending_topic],
    ["Room type", roomTypeLabel(request.room_type), roomTypeLabel(request.pending_room_type)],
    [
      "Room intent",
      roomIntentLabel(request.room_intent),
      roomIntentLabel(request.pending_room_intent),
    ],
    ["Issue type", issueTypeLabel(request.issue_type), issueTypeLabel(request.pending_issue_type)],
    ["Short summary", request.short_summary, request.pending_short_summary],
    ["Urgency", urgencyLabel(request.urgency_level), urgencyLabel(request.pending_urgency_level)],
    ["Scope", request.scope, request.pending_scope],
    ["Location", request.location, request.pending_location],
    ["Description", request.description, request.pending_description],
    ["Why now", request.why_now, request.pending_why_now],
    [
      "Public-interest reason",
      request.public_interest_reason,
      request.pending_public_interest_reason,
    ],
    [
      "Affected groups",
      caseListDisplay(request.affected_groups, affectedGroupLabel),
      caseListDisplay(request.pending_affected_groups, affectedGroupLabel),
    ],
    ["Affected scope", request.affected_scope, request.pending_affected_scope],
    ["Since when", request.impact_started_at, request.pending_impact_started_at],
    [
      "Recurring",
      request.is_recurring ? "Yes" : "No",
      request.pending_is_recurring === null
        ? null
        : request.pending_is_recurring
          ? "Yes"
          : "No",
    ],
    [
      "Responsible parties",
      caseListDisplay(request.responsible_parties),
      caseListDisplay(request.pending_responsible_parties),
    ],
    [
      "Previous complaint",
      request.prior_complaint_reference,
      request.pending_prior_complaint_reference,
    ],
    [
      "Official document note",
      request.official_document_note,
      request.pending_official_document_note,
    ],
    [
      "Desired outcomes",
      caseListDisplay(request.desired_outcomes, desiredOutcomeLabel),
      caseListDisplay(request.pending_desired_outcomes, desiredOutcomeLabel),
    ],
    [
      "First public action",
      request.first_public_action,
      request.pending_first_public_action,
    ],
    [
      "Source links",
      caseListDisplay(request.supporting_links),
      caseListDisplay(request.pending_supporting_links),
    ],
    [
      "Evidence note",
      request.evidence_note || "No note",
      request.pending_evidence_note || "No note",
    ],
  ].filter(([, current, pending]) => pending !== null && current !== pending);

  if (rows.length === 0) {
    return (
      <section className="rounded-lg bg-amber-500/10 p-3 text-sm leading-6 text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
        This review contains new evidence files. Approving will make accepted files available on the public issue.
      </section>
    );
  }

  return (
    <section className="rounded-lg bg-amber-500/10 p-3 ring-1 ring-amber-500/20">
      <h3 className="text-xs font-bold uppercase tracking-[0.14em] text-amber-700 dark:text-amber-300">
        Pending public changes
      </h3>
      <div className="mt-3 divide-y divide-amber-500/15 overflow-hidden rounded-lg bg-background/70 ring-1 ring-amber-500/15">
        {rows.map(([label, current, pending]) => (
          <div key={label} className="grid gap-2 p-3 text-sm lg:grid-cols-[8rem_1fr_1fr]">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              {label}
            </span>
            <span className="break-words text-muted-foreground">{current}</span>
            <span className="break-words font-semibold">{pending}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

function BriefBlock({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  if (!value) return null;

  return (
    <div className="rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </p>
      <p className="mt-2 text-sm leading-6 text-muted-foreground">{value}</p>
    </div>
  );
}

function caseListDisplay(
  values: string[] | null | undefined,
  labeler: (value: string) => string = (value) => value,
) {
  const visibleValues = values?.map(labeler).filter(Boolean) ?? [];
  return visibleValues.length ? visibleValues.join(", ") : null;
}

function CommentReviewCard({
  actionId,
  comment,
  reviewReason,
  onReasonChange,
  onReview,
}: {
  actionId: string | null;
  comment: PublicIssueComment;
  reviewReason: string;
  onReasonChange: (value: string) => void;
  onReview: (status: "visible" | "rejected" | "hidden") => void;
}) {
  const isActing = actionId === comment.id;

  return (
    <article className="rounded-lg bg-background/70 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <span className="font-bold text-foreground">
              {comment.author_display_name}
            </span>
            <span>{comment.author_role.replaceAll("_", " ")}</span>
            <span>·</span>
            <span>{formatDate(comment.created_at)}</span>
            <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-amber-700 dark:text-amber-300">
              Pending
            </span>
          </div>
          <Link
            href={`/issues/${comment.issue_slug}#discussion`}
            className="mt-2 inline-flex text-sm font-bold text-brand transition hover:text-foreground"
          >
            {comment.issue_title}
          </Link>
        </div>
      </div>

      <p className="mt-3 text-sm leading-6 text-foreground">{comment.body}</p>

      <div className="mt-4 grid gap-3 lg:grid-cols-[minmax(0,1fr)_14rem]">
        <textarea
          value={reviewReason}
          onChange={(event) => onReasonChange(event.target.value)}
          rows={3}
          placeholder="Optional approval note. Required when rejecting or hiding."
          className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 focus:ring-brand"
        />
        <div className="grid content-end gap-2">
          <Button
            type="button"
            size="sm"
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
            size="sm"
            disabled={isActing}
            onClick={() => onReview("visible")}
            className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
          >
            <Icon
              icon={
                isActing
                  ? "material-symbols:progress-activity"
                  : "material-symbols:check-rounded"
              }
              className={isActing ? "size-4 animate-spin" : "size-4"}
              aria-hidden="true"
            />
            Approve
          </Button>
        </div>
      </div>
    </article>
  );
}

function HelpApplicationReviewCard({
  actionId,
  application,
  onReview,
}: {
  actionId: string | null;
  application: IssueHelpApplication;
  onReview: (status: "approved" | "rejected") => void;
}) {
  const isActing = actionId === application.id;

  return (
    <article className="rounded-lg bg-background/70 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <span className="font-bold text-foreground">
              {application.applicant_display_name}
            </span>
            <span>offered {issueHelpLabel(application.help_type).toLowerCase()}</span>
            <span>·</span>
            <span>{formatDate(application.created_at)}</span>
            <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-amber-700 dark:text-amber-300">
              Pending
            </span>
          </div>
          <Link
            href={`/issues/${application.issue_slug}`}
            className="mt-2 inline-flex text-sm font-bold text-brand transition hover:text-foreground"
          >
            {application.issue_title}
          </Link>
          <p className="mt-2 text-sm leading-6 text-foreground">
            {application.note}
          </p>
          {application.credential_note ? (
            <p className="mt-3 rounded-lg bg-muted/20 p-3 text-xs leading-5 text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              Credentials: {application.credential_note}
            </p>
          ) : null}
        </div>
        <div className="flex shrink-0 flex-wrap justify-end gap-2">
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={isActing}
            onClick={() => onReview("rejected")}
            className="h-9 min-w-24 cursor-pointer disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
            Reject
          </Button>
          <Button
            type="button"
            size="sm"
            disabled={isActing}
            onClick={() => onReview("approved")}
            className="h-9 min-w-24 cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
          >
            <Icon icon="material-symbols:check-rounded" className="size-4" aria-hidden="true" />
            Assign
          </Button>
        </div>
      </div>
    </article>
  );
}

function ChallengeReviewCard({
  actionId,
  challenge,
  reviewReason,
  onReasonChange,
  onReview,
}: {
  actionId: string | null;
  challenge: PublicIssueChallenge;
  reviewReason: string;
  onReasonChange: (value: string) => void;
  onReview: (status: "accepted" | "rejected") => void;
}) {
  const isActing = actionId === challenge.id;

  return (
    <article className="rounded-lg bg-background/70 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <span className="font-bold text-foreground">
              {challenge.challenger_display_name}
            </span>
            <span>·</span>
            <span>{formatDate(challenge.created_at)}</span>
            <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-amber-700 dark:text-amber-300">
              Challenge
            </span>
          </div>
          <Link
            href={`/issues/${challenge.issue_slug}#challenges`}
            className="mt-2 inline-flex text-sm font-bold text-brand transition hover:text-foreground"
          >
            {challenge.issue_title}
          </Link>
        </div>
      </div>

      <div className="mt-3 rounded-lg bg-muted/20 p-3 ring-1 ring-border/15 dark:ring-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
          {challenge.reason}
        </p>
        <p className="mt-2 text-sm leading-6 text-foreground">{challenge.details}</p>
        {challenge.evidence_note ? (
          <p className="mt-3 text-xs font-semibold leading-5 text-muted-foreground">
            Evidence: {challenge.evidence_note}
          </p>
        ) : null}
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-[minmax(0,1fr)_14rem]">
        <textarea
          value={reviewReason}
          onChange={(event) => onReasonChange(event.target.value)}
          rows={3}
          placeholder="Optional acceptance note. Required when rejecting."
          className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 focus:ring-brand"
        />
        <div className="grid content-end gap-2">
          <Button
            type="button"
            size="sm"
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
            size="sm"
            disabled={isActing}
            onClick={() => onReview("accepted")}
            className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
          >
            <Icon
              icon={
                isActing
                  ? "material-symbols:progress-activity"
                  : "material-symbols:check-rounded"
              }
              className={isActing ? "size-4 animate-spin" : "size-4"}
              aria-hidden="true"
            />
            Accept
          </Button>
        </div>
      </div>
    </article>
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

function moderatorReviewScopeSummary(user: CroxUser | null) {
  if (user?.platform_role !== "moderator") return null;

  const reviewAssignments = (user.moderator_assignments ?? []).filter((assignment) =>
    assignment.allowed_actions.includes("review_issue_requests"),
  );
  if (reviewAssignments.length === 0) {
    return "Your moderator account has no active review assignment.";
  }

  const scopes = reviewAssignments.map((assignment) => {
    const district = assignment.district ? ` / ${assignment.district}` : "";
    const topics =
      assignment.topics.length > 0 ? ` · ${assignment.topics.join(", ")}` : "";
    return `${assignment.state}${district}${topics}`;
  });
  return `Showing requests in your assigned area: ${scopes.join("; ")}.`;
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

function helpTypesForReview(request: IssueRequest) {
  if (request.pending_update_created_at && request.pending_requested_help_types) {
    return request.pending_requested_help_types;
  }
  return request.requested_help_types;
}

function reviewerLabel(reviewer: IssueRequestReviewer) {
  return reviewer.display_name || reviewer.email || "Reviewer";
}

function createdAfterForAgeFilter(ageFilter: AgeFilter) {
  const selectedAge = ageFilters.find((filter) => filter.value === ageFilter);
  if (!selectedAge?.days) {
    return undefined;
  }

  const createdAfter = new Date();
  createdAfter.setDate(createdAfter.getDate() - selectedAge.days);
  return createdAfter.toISOString();
}
