"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { IssueAttachmentList } from "@/components/app/issue-attachment-list";
import { IssueBylineChoice } from "@/components/app/issue-byline-choice";
import {
  IssueLocationPicker,
  type IssueCoordinates,
} from "@/components/app/issue-location-picker";
import { IssuePinMap } from "@/components/app/issue-pin-map";
import { RequestDetailSkeleton } from "@/components/app/loading-skeletons";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  getIssueRequest,
  deleteIssueRequest,
  reviewIssueRequest,
  updateIssueRequest,
  type DuplicateCheckStatus,
  type IssueRequest,
  type IssueRequestCreatePayload,
  type IssueRequestStatus,
} from "@/lib/crox-issue-requests";
import { can } from "@/lib/crox-permissions";
import { croxQueryKeys } from "@/lib/crox-query-keys";
import {
  issueScopeOptions,
  issueTopicOptions,
  normalizeCustomIssueTopic,
} from "@/lib/issue-taxonomy";
import {
  affectedGroupLabel,
  affectedGroupOptions,
  defaultIssuePolicies,
  defaultRoomIntentForType,
  desiredOutcomeLabel,
  desiredOutcomeOptions,
  issueOwnershipLabel,
  issueOwnershipOptions,
  issueTypeLabel,
  issueTypeOptions,
  roomIntentLabel,
  roomIntentOptions,
  roomTypeLabel,
  roomTypeNeedsIssueFrame,
  roomTypeOptions,
  roomPolicyLabel,
  type AffectedGroup,
  type DesiredOutcome,
  type IssueClipPolicy,
  type IssueCommentPolicy,
  type IssueCreatorIdentityPolicy,
  type IssueEvidencePolicy,
  type IssueOwnershipMode,
  type IssueType,
  type IssueUrgencyLevel,
  type RoomIntent,
  type RoomType,
  toggleCaseListValue,
  urgencyLabel,
  urgencyOptions,
} from "@/lib/issue-brief";
import { issueHelpOptions, toggleIssueHelpType } from "@/lib/issue-help";
import { cn } from "@/lib/utils";

const statusMeta = {
  submitted: {
    label: "Under review",
    icon: "material-symbols:hourglass-top-rounded",
    className: "bg-muted text-muted-foreground ring-border/25",
  },
  approved: {
    label: "Approved",
    icon: "material-symbols:check-circle-rounded",
    className: "bg-brand/10 text-brand ring-brand/20",
  },
  rejected: {
    label: "Rejected",
    icon: "material-symbols:cancel-rounded",
    className: "bg-destructive/10 text-destructive ring-destructive/20",
  },
  duplicate_redirected: {
    label: "Redirected",
    icon: "material-symbols:call-merge-rounded",
    className: "bg-sky-500/10 text-sky-700 ring-sky-500/20 dark:text-sky-300",
  },
} satisfies Record<
  IssueRequestStatus,
  { label: string; icon: string; className: string }
>;

export default function IssueRequestDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { getToken } = useAuth();
  const queryClient = useQueryClient();
  const { user } = useCurrentCroxUser();
  const [reviewReasonDraft, setReviewReasonDraft] = useState<{
    requestId: string;
    value: string;
  } | null>(null);
  const [actionStatus, setActionStatus] = useState<"approved" | "rejected" | null>(
    null,
  );
  const [isEditing, setIsEditing] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const canReview = can(user, "issue_request:review_issue_request");
  const requestQuery = useQuery({
    queryKey: croxQueryKeys.issueRequests.detail(params.id),
    queryFn: () => getIssueRequest(params.id, getToken),
    enabled: Boolean(params.id),
  });
  const request = requestQuery.data ?? null;
  const reviewReason =
    reviewReasonDraft?.requestId === params.id
      ? reviewReasonDraft.value
      : request?.review_reason ?? "";
  const isLoading = requestQuery.isLoading;
  const queryErrorMessage =
    requestQuery.error instanceof Error
      ? requestQuery.error.message
      : requestQuery.error
        ? "Issue request could not be loaded."
        : null;
  const reviewMutation = useMutation({
    mutationFn: ({
      status,
      reason,
    }: {
      status: "approved" | "rejected";
      reason: string;
    }) => reviewIssueRequest(params.id, { status, review_reason: reason }, getToken),
  });
  const editMutation = useMutation({
    mutationFn: (payload: IssueRequestCreatePayload) =>
      updateIssueRequest(params.id, payload, getToken),
  });
  const deleteMutation = useMutation({
    mutationFn: (issueRequestId: string) => deleteIssueRequest(issueRequestId, getToken),
  });

  async function refetchRequest() {
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.detail(params.id),
    });
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.attachments(params.id),
    });
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.mine(),
    });
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.all,
    });
    return requestQuery.refetch();
  }

  async function submitReview(status: "approved" | "rejected") {
    const reason = reviewReason.trim();
    if (status === "rejected" && !reason) {
      setErrorMessage("Add a reason before rejecting this request.");
      return;
    }

    setActionStatus(status);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedRequest = await reviewMutation.mutateAsync({ status, reason });
      queryClient.setQueryData(
        croxQueryKeys.issueRequests.detail(params.id),
        updatedRequest,
      );
      await refetchRequest();
      setStatusMessage(
        updatedRequest.pending_update_created_at === null
          ? "Review decision saved. Public room is up to date."
          : "Review decision saved.",
      );
      setReviewReasonDraft({
        requestId: params.id,
        value: updatedRequest.review_reason ?? "",
      });
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Review decision could not be saved.",
      );
    } finally {
      setActionStatus(null);
    }
  }

  async function submitEdit(payload: IssueRequestCreatePayload) {
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedRequest = await editMutation.mutateAsync(payload);
      queryClient.setQueryData(
        croxQueryKeys.issueRequests.detail(params.id),
        updatedRequest,
      );
      await refetchRequest();
      setIsEditing(false);
      setStatusMessage(
        updatedRequest.pending_update_created_at
          ? "Edit saved for moderator approval. The public issue room is unchanged for now."
          : "Request updated.",
      );
      setReviewReasonDraft({
        requestId: params.id,
        value: updatedRequest.review_reason ?? "",
      });
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Issue request could not be updated.",
      );
    }
  }

  async function deleteRequest() {
    if (!request) return;
    const confirmed = window.confirm(
      "Delete this issue request and its attached files from review? This cannot be undone.",
    );
    if (!confirmed) return;

    setErrorMessage(null);
    setStatusMessage(null);

    try {
      await deleteMutation.mutateAsync(request.id);
      await queryClient.invalidateQueries({
        queryKey: croxQueryKeys.issueRequests.all,
      });
      await queryClient.invalidateQueries({ queryKey: croxQueryKeys.issues.all });
      router.push("/requests");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Issue request could not be deleted.",
      );
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Issue request
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Request details.
            </h1>
          </div>
          <Button size="sm" variant="secondary" asChild>
            <Link href="/requests">
              <Icon
                icon="material-symbols:arrow-back-rounded"
                className="size-4"
                aria-hidden="true"
              />
              Requests
            </Link>
          </Button>
        </div>
      </header>

      <section className="space-y-4 px-4 py-5 pb-24">
        {errorMessage || queryErrorMessage ? (
          <div className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">
                {errorMessage ?? queryErrorMessage}
              </p>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => void refetchRequest()}
              >
                Retry
              </Button>
            </div>
          </div>
        ) : null}

        {statusMessage ? (
          <div className="rounded-xl bg-brand/10 p-4 text-sm font-semibold text-brand ring-1 ring-brand/20">
            {statusMessage}
          </div>
        ) : null}

        {isLoading ? (
          <RequestDetailSkeleton />
        ) : null}

        {!isLoading && request ? (
          <IssueRequestDetail
            actionStatus={actionStatus}
            canDelete={
              request.status !== "approved" &&
              (user?.id === request.creator_user_id ||
                user?.platform_role === "admin")
            }
            canEdit={user?.id === request.creator_user_id}
            canReview={canReview}
            isDeleting={deleteMutation.isPending}
            isEditing={isEditing}
            isSavingEdit={editMutation.isPending}
            request={request}
            reviewReason={reviewReason}
            onCancelEdit={() => setIsEditing(false)}
            onDelete={() => void deleteRequest()}
            onEdit={() => setIsEditing(true)}
            onEditSubmit={(payload) => void submitEdit(payload)}
            onReasonChange={(value) => setReviewReasonDraft({ requestId: params.id, value })}
            onReview={(status) => void submitReview(status)}
          />
        ) : null}
      </section>
    </>
  );
}

function IssueRequestDetail({
  actionStatus,
  canDelete,
  canEdit,
  canReview,
  isDeleting,
  isEditing,
  isSavingEdit,
  request,
  reviewReason,
  onCancelEdit,
  onDelete,
  onEdit,
  onEditSubmit,
  onReasonChange,
  onReview,
}: {
  actionStatus: "approved" | "rejected" | null;
  canDelete: boolean;
  canEdit: boolean;
  canReview: boolean;
  isDeleting: boolean;
  isEditing: boolean;
  isSavingEdit: boolean;
  request: IssueRequest;
  reviewReason: string;
  onCancelEdit: () => void;
  onDelete: () => void;
  onEdit: () => void;
  onEditSubmit: (payload: IssueRequestCreatePayload) => void;
  onReasonChange: (value: string) => void;
  onReview: (status: "approved" | "rejected") => void;
}) {
  const meta = statusMeta[request.status];
  const latitude = request.latitude;
  const longitude = request.longitude;
  const hasCoordinates = latitude !== null && longitude !== null;
  const hasPendingUpdate = request.pending_update_created_at !== null;
  const canReviewCurrentState = request.status === "submitted" || hasPendingUpdate;

  return (
    <div className="space-y-4">
      <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={request.status} />
              <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black text-brand">
                {request.topic}
              </span>
              <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                {request.scope}
              </span>
              <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-bold text-brand">
                {roomTypeLabel(request.pending_room_type ?? request.room_type)}
              </span>
              {roomIntentLabel(request.pending_room_intent ?? request.room_intent) ? (
                <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  {roomIntentLabel(request.pending_room_intent ?? request.room_intent)}
                </span>
              ) : null}
              {request.issue_type ? (
                <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  {issueTypeLabel(request.issue_type)}
                </span>
              ) : null}
              {request.urgency_level ? (
                <span className="rounded-full bg-destructive/10 px-2.5 py-1 text-[11px] font-bold text-destructive">
                  {urgencyLabel(request.urgency_level)}
                </span>
              ) : null}
            </div>
            <h2 className="mt-3 text-xl font-black leading-7">{request.title}</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground">
              {request.short_summary ?? request.description}
            </p>
          </div>
          <div className="rounded-lg bg-background/70 px-3 py-2 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            Submitted {formatDateTime(request.created_at)}
          </div>
        </div>
      </section>

      {request.pending_update_created_at ? (
        <section className="rounded-xl bg-amber-500/10 p-4 text-sm leading-6 text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
          <h3 className="flex items-center gap-2 font-bold">
            <Icon icon="material-symbols:edit-document-rounded" className="size-4" aria-hidden="true" />
            Edit waiting for approval
          </h3>
          <p className="mt-1">
            The public issue room still shows the last approved version. These
            changes will appear in the feed only after moderator approval.
          </p>
        </section>
      ) : null}

      {hasPendingUpdate ? <PendingUpdateSummary request={request} /> : null}

      {canEdit ? (
        isEditing ? (
          <IssueRequestEditForm
            isSaving={isSavingEdit}
            request={request}
            onCancel={onCancelEdit}
            onSubmit={onEditSubmit}
          />
        ) : (
          <div className="flex flex-wrap justify-end gap-2">
            {canDelete ? (
              <Button
                type="button"
                size="sm"
                variant="secondary"
                disabled={isDeleting}
                onClick={onDelete}
                className="h-8 cursor-pointer px-2.5 text-xs text-destructive hover:bg-destructive/10 hover:text-destructive disabled:cursor-not-allowed"
              >
                <Icon
                  icon={
                    isDeleting
                      ? "material-symbols:progress-activity"
                      : "material-symbols:delete-outline-rounded"
                  }
                  className={cn("size-4", isDeleting && "animate-spin")}
                  aria-hidden="true"
                />
                Delete
              </Button>
            ) : null}
            <Button type="button" size="sm" variant="secondary" onClick={onEdit}>
              <Icon icon="material-symbols:edit-rounded" className="size-4" aria-hidden="true" />
              Edit request
            </Button>
          </div>
        )
      ) : null}

      <div className="grid gap-4">
        <section className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <FactItem
              icon="material-symbols:location-on-rounded"
              label="Location"
              value={request.location}
            />
            <FactItem
              icon="material-symbols:my-location-rounded"
              label="Coordinates"
              value={
                hasCoordinates
                  ? `${latitude.toFixed(5)}, ${longitude.toFixed(5)}`
                  : "Not provided"
              }
            />
            <FactItem
              icon="material-symbols:content-copy-outline-rounded"
              label="Duplicate check"
              value={duplicateLabel(request.duplicate_check_status)}
            />
            <FactItem
              icon={meta.icon}
              label="Review status"
              value={meta.label}
            />
          </div>

          <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <h3 className="text-sm font-bold">Issue brief</h3>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              <BriefDetail label="Detailed problem" value={request.description} />
              <BriefDetail label="Why now?" value={request.why_now} />
              <BriefDetail
                label="Public-interest reason"
                value={request.public_interest_reason}
              />
              <BriefDetail
                label="Evidence note"
                value={request.evidence_note || "No evidence note was added."}
              />
            </div>
          </section>

          <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <h3 className="text-sm font-bold">Impact</h3>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              <ListDetail
                label="Affected groups"
                values={request.affected_groups?.map(affectedGroupLabel)}
              />
              <BriefDetail
                label="Count, area, or scope affected"
                value={request.affected_scope}
              />
              <BriefDetail label="Since when?" value={request.impact_started_at} />
              <BriefDetail
                label="Recurring"
                value={request.is_recurring ? "Yes" : "No"}
              />
            </div>
          </section>

          <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <h3 className="text-sm font-bold">Accountability</h3>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              <ListDetail
                label="Who should respond?"
                values={request.responsible_parties}
              />
              <BriefDetail
                label="Previous complaint / reference"
                value={request.prior_complaint_reference}
              />
              <BriefDetail
                label="Official document note"
                value={request.official_document_note}
              />
            </div>
          </section>

          <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <h3 className="text-sm font-bold">Action needed</h3>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              <ListDetail
                label="Desired outcomes"
                values={request.desired_outcomes?.map(desiredOutcomeLabel)}
              />
              <BriefDetail
                label="First public action"
                value={request.first_public_action}
              />
              <ListDetail label="Source links" values={request.supporting_links} />
            </div>
          </section>

          {hasCoordinates ? (
            <IssuePinMap
              latitude={latitude}
              longitude={longitude}
              label={`${request.title} map location`}
              className="h-72"
            />
          ) : (
            <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
              <h3 className="text-sm font-bold">Map location</h3>
              <p className="mt-2 text-sm text-muted-foreground">
                No coordinates were saved for this request.
              </p>
            </section>
          )}

          <IssueAttachmentList
            canUpload={canEdit}
            issueRequestId={request.id}
            requestPreview={{
              title: request.pending_title ?? request.title,
              description: request.pending_description ?? request.description,
              topic: request.pending_topic ?? request.topic,
              scope: request.pending_scope ?? request.scope,
              location: request.pending_location ?? request.location,
              evidenceNote: request.pending_evidence_note ?? request.evidence_note,
              statusLabel: hasPendingUpdate
                ? "Pending edit preview"
                : "Request preview",
            }}
          />

          {request.duplicate_check_status === "possible_duplicate" ? (
            <section className="rounded-xl bg-amber-500/10 p-4 text-sm leading-6 text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
              <h3 className="flex items-center gap-2 font-bold">
                <Icon
                  icon="material-symbols:content-copy-outline-rounded"
                  className="size-4"
                  aria-hidden="true"
                />
                Possible duplicate
              </h3>
              <p className="mt-1">
                Compare this request before deciding. Matching request:
                {" "}
                {request.possible_duplicate_issue_request_id ?? "not available"}.
              </p>
            </section>
          ) : null}

          {request.status === "duplicate_redirected" ? (
            <section className="rounded-xl bg-sky-500/10 p-4 text-sm leading-6 text-sky-700 ring-1 ring-sky-500/20 dark:text-sky-300">
              <h3 className="flex items-center gap-2 font-bold">
                <Icon
                  icon="material-symbols:call-merge-rounded"
                  className="size-4"
                  aria-hidden="true"
                />
                Redirected to an existing room
              </h3>
              <p className="mt-1">
                A similar issue room already exists, so this request was closed to keep
                attention focused in one place. Add evidence or updates in the existing room.
              </p>
            </section>
          ) : null}

          {request.review_reason ? (
            <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
              <h3 className="text-sm font-bold">Decision reason</h3>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                {request.review_reason}
              </p>
            </section>
          ) : null}
        </section>

        {canReview && canReviewCurrentState ? (
          <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <h3 className="text-sm font-bold">
              {hasPendingUpdate ? "Review pending edit" : "Review decision"}
            </h3>
            <label className="mt-3 block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Reason
              </span>
              <textarea
                value={reviewReason}
                onChange={(event) => onReasonChange(event.target.value)}
                rows={4}
                placeholder="Required when rejecting. Useful for approvals too."
                className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 focus:ring-brand"
              />
            </label>
            <div className="mt-3 flex flex-wrap justify-end gap-2">
              <Button
                type="button"
                variant="secondary"
                disabled={actionStatus !== null}
                onClick={() => onReview("rejected")}
                className="cursor-pointer disabled:cursor-not-allowed"
              >
                <Icon
                  icon="material-symbols:close-rounded"
                  className="size-4"
                  aria-hidden="true"
                />
                Reject
              </Button>
              <Button
                type="button"
                disabled={actionStatus !== null}
                onClick={() => onReview("approved")}
                className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
              >
                <Icon
                  icon={
                    actionStatus === "approved"
                      ? "material-symbols:progress-activity"
                      : "material-symbols:check-rounded"
                  }
                  className={cn("size-4", actionStatus === "approved" && "animate-spin")}
                  aria-hidden="true"
                />
                Approve
              </Button>
            </div>
          </section>
        ) : null}
      </div>
    </div>
  );
}

function FactItem({
  icon,
  label,
  value,
}: {
  icon: string;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        <Icon icon={icon} className="size-4 text-brand" aria-hidden="true" />
        {label}
      </p>
      <p className="mt-2 break-words text-sm font-semibold leading-6">{value}</p>
    </div>
  );
}

function BriefDetail({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  if (!value) return null;

  return (
    <div className="rounded-lg bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </p>
      <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
        {value}
      </p>
    </div>
  );
}

function ListDetail({
  label,
  values,
}: {
  label: string;
  values: string[] | null | undefined;
}) {
  const visibleValues = values?.filter(Boolean) ?? [];
  if (visibleValues.length === 0) return null;

  return (
    <div className="rounded-lg bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </p>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {visibleValues.map((value) => (
          <span
            key={value}
            className="rounded-full bg-muted px-2 py-1 text-xs font-bold text-muted-foreground"
          >
            {value}
          </span>
        ))}
      </div>
    </div>
  );
}

function formatCaseList(values: string[] | null | undefined) {
  const visibleValues = values?.filter(Boolean) ?? [];
  return visibleValues.length ? visibleValues.join(", ") : null;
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
    [
      "Ownership",
      issueOwnershipLabel(request.ownership_mode),
      request.pending_ownership_mode === null
        ? null
        : issueOwnershipLabel(request.pending_ownership_mode),
    ],
    [
      "Comments",
      roomPolicyLabel(request.comments_policy),
      request.pending_comments_policy === null
        ? null
        : roomPolicyLabel(request.pending_comments_policy),
    ],
    [
      "Evidence",
      roomPolicyLabel(request.evidence_policy),
      request.pending_evidence_policy === null
        ? null
        : roomPolicyLabel(request.pending_evidence_policy),
    ],
    [
      "Clips",
      roomPolicyLabel(request.clips_policy),
      request.pending_clips_policy === null
        ? null
        : roomPolicyLabel(request.pending_clips_policy),
    ],
    [
      "Creator identity",
      roomPolicyLabel(request.creator_identity_policy),
      request.pending_creator_identity_policy === null
        ? null
        : roomPolicyLabel(request.pending_creator_identity_policy),
    ],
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
      formatCaseList(request.affected_groups?.map(affectedGroupLabel)),
      formatCaseList(request.pending_affected_groups?.map(affectedGroupLabel)),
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
      formatCaseList(request.responsible_parties),
      formatCaseList(request.pending_responsible_parties),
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
      formatCaseList(request.desired_outcomes?.map(desiredOutcomeLabel)),
      formatCaseList(request.pending_desired_outcomes?.map(desiredOutcomeLabel)),
    ],
    [
      "First public action",
      request.first_public_action,
      request.pending_first_public_action,
    ],
    [
      "Source links",
      formatCaseList(request.supporting_links),
      formatCaseList(request.pending_supporting_links),
    ],
    ["Evidence note", request.evidence_note || "No note", request.pending_evidence_note || "No note"],
  ].filter(([, current, pending]) => pending !== null && current !== pending);

  if (rows.length === 0) return null;

  return (
    <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <h3 className="text-sm font-bold">Pending changes</h3>
      <div className="mt-3 divide-y divide-border/30 overflow-hidden rounded-lg bg-background/70 ring-1 ring-border/20 dark:divide-white/8 dark:ring-white/8">
        {rows.map(([label, current, pending]) => (
          <div key={label} className="grid gap-2 p-3 text-sm sm:grid-cols-[8rem_1fr_1fr]">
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

function IssueRequestEditForm({
  isSaving,
  request,
  onCancel,
  onSubmit,
}: {
  isSaving: boolean;
  request: IssueRequest;
  onCancel: () => void;
  onSubmit: (payload: IssueRequestCreatePayload) => void;
}) {
  const pending = request.pending_update_created_at !== null;
  const initialTopic = request.pending_topic ?? request.topic;
  const knownTopic = issueTopicOptions.find(
    (option) =>
      option.value === initialTopic.toLowerCase() ||
      option.label.toLowerCase() === initialTopic.toLowerCase(),
  );
  const [title, setTitle] = useState(request.pending_title ?? request.title);
  const [description, setDescription] = useState(
    request.pending_description ?? request.description,
  );
  const [roomType, setRoomType] = useState<RoomType>(
    request.pending_room_type ?? request.room_type ?? "issue",
  );
  const [roomIntent, setRoomIntent] = useState<RoomIntent>(
    request.pending_room_intent ?? request.room_intent ?? "action_needed",
  );
  const [issueType, setIssueType] = useState<IssueType | "">(
    request.pending_issue_type ?? request.issue_type ?? "",
  );
  const [shortSummary, setShortSummary] = useState(
    request.pending_short_summary ?? request.short_summary ?? "",
  );
  const [urgencyLevel, setUrgencyLevel] = useState<IssueUrgencyLevel | "">(
    request.pending_urgency_level ?? request.urgency_level ?? "",
  );
  const [ownershipMode, setOwnershipMode] = useState<IssueOwnershipMode>(
    request.pending_ownership_mode ?? request.ownership_mode,
  );
  const [roomPolicies, setRoomPolicies] = useState<{
    comments_policy: IssueCommentPolicy;
    evidence_policy: IssueEvidencePolicy;
    clips_policy: IssueClipPolicy;
    creator_identity_policy: IssueCreatorIdentityPolicy;
  }>(() => {
    const defaults = defaultIssuePolicies(
      request.pending_ownership_mode ?? request.ownership_mode,
    );
    return {
      comments_policy:
        request.pending_comments_policy ??
        request.comments_policy ??
        defaults.comments_policy,
      evidence_policy:
        request.pending_evidence_policy ??
        request.evidence_policy ??
        defaults.evidence_policy,
      clips_policy:
        request.pending_clips_policy ?? request.clips_policy ?? defaults.clips_policy,
      creator_identity_policy:
        request.pending_creator_identity_policy ??
        request.creator_identity_policy ??
        defaults.creator_identity_policy,
    };
  });
  const [whyNow, setWhyNow] = useState(
    request.pending_why_now ?? request.why_now ?? "",
  );
  const [publicInterestReason, setPublicInterestReason] = useState(
    request.pending_public_interest_reason ?? request.public_interest_reason ?? "",
  );
  const [affectedGroups, setAffectedGroups] = useState<AffectedGroup[]>(
    request.pending_affected_groups ?? request.affected_groups ?? [],
  );
  const [affectedScope, setAffectedScope] = useState(
    request.pending_affected_scope ?? request.affected_scope ?? "",
  );
  const [impactStartedAt, setImpactStartedAt] = useState(
    request.pending_impact_started_at ?? request.impact_started_at ?? "",
  );
  const [isRecurring, setIsRecurring] = useState(
    request.pending_is_recurring ?? request.is_recurring ?? false,
  );
  const [responsibleParties, setResponsibleParties] = useState(
    listToTextarea(
      request.pending_responsible_parties ?? request.responsible_parties ?? [],
    ),
  );
  const [priorComplaintReference, setPriorComplaintReference] = useState(
    request.pending_prior_complaint_reference ??
      request.prior_complaint_reference ??
      "",
  );
  const [officialDocumentNote, setOfficialDocumentNote] = useState(
    request.pending_official_document_note ?? request.official_document_note ?? "",
  );
  const [desiredOutcomes, setDesiredOutcomes] = useState<DesiredOutcome[]>(
    request.pending_desired_outcomes ?? request.desired_outcomes ?? [],
  );
  const [firstPublicAction, setFirstPublicAction] = useState(
    request.pending_first_public_action ?? request.first_public_action ?? "",
  );
  const [supportingLinks, setSupportingLinks] = useState(
    listToTextarea(request.pending_supporting_links ?? request.supporting_links ?? []),
  );
  const [selectedTopic, setSelectedTopic] = useState(knownTopic?.value ?? "other");
  const [customTopic, setCustomTopic] = useState(knownTopic ? "" : initialTopic);
  const [selectedScope, setSelectedScope] = useState(
    request.pending_scope ?? request.scope,
  );
  const [state, setState] = useState(request.pending_state ?? request.state ?? "");
  const [district, setDistrict] = useState(
    request.pending_district ?? request.district ?? "",
  );
  const [location, setLocation] = useState(
    request.pending_location ?? request.location,
  );
  const [coordinates, setCoordinates] = useState<IssueCoordinates | null>(() => {
    const latitude = request.pending_latitude ?? request.latitude;
    const longitude = request.pending_longitude ?? request.longitude;
    if (latitude === null || longitude === null) return null;
    return { latitude, longitude };
  });
  const [evidenceNote, setEvidenceNote] = useState(
    request.pending_evidence_note ?? request.evidence_note,
  );
  const [showCreatorName, setShowCreatorName] = useState(
    request.pending_show_creator_name ?? request.show_creator_name,
  );
  const [selectedHelpTypes, setSelectedHelpTypes] = useState<string[]>(
    request.pending_requested_help_types ?? request.requested_help_types,
  );
  const [formError, setFormError] = useState<string | null>(null);
  const selectedRoomTypeOption = roomTypeOptions.find(
    (option) => option.value === roomType,
  );
  const selectedRoomIntentOption = roomIntentOptions.find(
    (option) => option.value === roomIntent,
  );
  const needsActionDetails =
    roomIntent === "action_needed" || roomTypeNeedsIssueFrame(roomType);

  function handleRoomTypeChange(nextRoomType: RoomType) {
    setRoomType(nextRoomType);
    setRoomIntent(defaultRoomIntentForType(nextRoomType));
    if (nextRoomType === "personal_case") {
      setOwnershipMode("personal_issue");
      setRoomPolicies(defaultIssuePolicies("personal_issue"));
      setShowCreatorName(false);
      return;
    }
    if (ownershipMode === "personal_issue") {
      setOwnershipMode("public_issue");
      setRoomPolicies(defaultIssuePolicies("public_issue"));
    }
  }

  function submitEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);

    if (title.trim().length < 12) {
      setFormError("Add a clearer room title with at least 12 characters.");
      return;
    }

    if (roomTypeNeedsIssueFrame(roomType) && !issueType) {
      setFormError("Select the issue type.");
      return;
    }

    if (shortSummary.trim().length < 30 || shortSummary.trim().length > 220) {
      setFormError("Add a public summary between 30 and 220 characters.");
      return;
    }

    if (description.trim().length < 80) {
      setFormError("Add detailed room context with at least 80 characters.");
      return;
    }

    if (!urgencyLevel) {
      setFormError("Select the urgency level.");
      return;
    }

    if (whyNow.trim().length < 30) {
      setFormError("Explain why this room should be opened now.");
      return;
    }

    if (publicInterestReason.trim().length < 30) {
      setFormError("Explain why this room matters publicly.");
      return;
    }

    if (needsActionDetails && affectedGroups.length === 0) {
      setFormError("Select who is affected.");
      return;
    }

    if (needsActionDetails && affectedScope.trim().length < 10) {
      setFormError("Add the affected count, area, or public scope.");
      return;
    }

    if (needsActionDetails && responsibleParties.trim().length < 2) {
      setFormError("Add who should respond, or write unknown.");
      return;
    }

    if (needsActionDetails && desiredOutcomes.length === 0) {
      setFormError("Select at least one desired outcome.");
      return;
    }

    if (needsActionDetails && firstPublicAction.trim().length < 20) {
      setFormError("Add the first public action Croxz should support.");
      return;
    }

    if (state.trim().length < 2) {
      setFormError("Add the state for this room.");
      return;
    }

    if (location.trim().length < 2) {
      setFormError("Add the place name.");
      return;
    }

    if (!coordinates) {
      setFormError("Choose the room location on the map.");
      return;
    }

    const topic =
      selectedTopic === "other"
        ? normalizeCustomIssueTopic(customTopic)
        : selectedTopic;
    if (selectedTopic === "other" && topic.length < 2) {
      setFormError("Name the category for this room.");
      return;
    }

    onSubmit({
      title: title.trim(),
      description: description.trim(),
      topic,
      room_type: roomType,
      room_intent: roomIntent,
      issue_type: issueType || null,
      short_summary: shortSummary.trim(),
      urgency_level: urgencyLevel,
      why_now: whyNow.trim(),
      public_interest_reason: publicInterestReason.trim(),
      ownership_mode: ownershipMode,
      comments_policy: roomPolicies.comments_policy,
      evidence_policy: roomPolicies.evidence_policy,
      clips_policy: roomPolicies.clips_policy,
      creator_identity_policy: roomPolicies.creator_identity_policy,
      affected_groups: affectedGroups,
      affected_scope: affectedScope.trim(),
      impact_started_at: impactStartedAt.trim() || null,
      is_recurring: isRecurring,
      responsible_parties: splitTextareaList(responsibleParties),
      prior_complaint_reference: priorComplaintReference.trim() || null,
      official_document_note: officialDocumentNote.trim() || null,
      desired_outcomes: desiredOutcomes,
      first_public_action: firstPublicAction.trim(),
      supporting_links: splitTextareaList(supportingLinks),
      scope: selectedScope,
      state: state.trim(),
      district: district.trim() || null,
      location: location.trim(),
      latitude: Number(coordinates.latitude.toFixed(6)),
      longitude: Number(coordinates.longitude.toFixed(6)),
      evidence_note: evidenceNote.trim(),
      show_creator_name: showCreatorName,
      requested_help_types: selectedHelpTypes,
    });
  }

  return (
    <form
      onSubmit={submitEdit}
      className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold">
            {pending ? "Edit pending request" : "Edit request"}
          </h3>
          <p className="mt-1 text-sm text-muted-foreground">
            {request.status === "approved"
              ? "Saved edits stay hidden until a moderator approves them."
              : "Saved edits update the request that moderators will review."}
          </p>
        </div>
        <Button type="button" size="sm" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>

      {formError ? (
        <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
          {formError}
        </p>
      ) : null}

      <div className="mt-4 grid gap-4">
        <section className="rounded-xl bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Room type
          </h4>
          <div className="mt-3 grid gap-3 lg:grid-cols-2">
            <label className="grid gap-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Room type
              </span>
              <select
                value={roomType}
                onChange={(event) =>
                  handleRoomTypeChange(event.target.value as RoomType)
                }
                className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {roomTypeOptions.map((type) => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
              <span className="text-xs leading-5 text-muted-foreground">
                {selectedRoomTypeOption?.hint}
              </span>
            </label>

            <label className="grid gap-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Room intent
              </span>
              <select
                value={roomIntent}
                onChange={(event) => setRoomIntent(event.target.value as RoomIntent)}
                className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {roomIntentOptions.map((intent) => (
                  <option key={intent.value} value={intent.value}>
                    {intent.label}
                  </option>
                ))}
              </select>
              <span className="text-xs leading-5 text-muted-foreground">
                {selectedRoomIntentOption?.hint}
              </span>
            </label>
          </div>
        </section>

        <section className="rounded-xl bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Room ownership
          </h4>
          <div className="mt-3 grid gap-2 lg:grid-cols-2">
            {issueOwnershipOptions.map((option) => {
              const selected = ownershipMode === option.value;

              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setOwnershipMode(option.value);
                    setRoomPolicies(defaultIssuePolicies(option.value));
                    setShowCreatorName(false);
                  }}
                  className={cn(
                    "rounded-xl p-3 text-left ring-1 transition",
                    selected
                      ? "bg-brand/10 text-foreground ring-brand/35"
                      : "bg-muted/20 text-muted-foreground ring-border/25 hover:bg-muted/35 hover:text-foreground",
                  )}
                >
                  <span className="flex items-center gap-2 text-sm font-bold">
                    <Icon
                      icon={
                        selected
                          ? "material-symbols:radio-button-checked"
                          : "material-symbols:radio-button-unchecked"
                      }
                      className="size-4 text-brand"
                      aria-hidden="true"
                    />
                    {option.label}
                  </span>
                  <span className="mt-2 block text-xs leading-5">
                    {option.summary}
                  </span>
                  <span className="mt-2 block text-xs font-semibold leading-5 text-muted-foreground">
                    {option.consequence}
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Room title
          </span>
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <div className="grid items-start gap-4 lg:grid-cols-2">
          <div className="grid gap-2 self-start">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              {roomTypeNeedsIssueFrame(roomType) ? "Issue type" : "Public-interest frame"}
            </span>
            <select
              value={issueType}
              onChange={(event) => setIssueType(event.target.value as IssueType)}
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            >
              <option value="">
                {roomTypeNeedsIssueFrame(roomType)
                  ? "Select issue type"
                  : "Optional frame"}
              </option>
              {issueTypeOptions.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label} - {type.hint}
                </option>
              ))}
            </select>
          </div>

          <div className="grid gap-2 self-start">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Urgency
            </span>
            <select
              value={urgencyLevel}
              onChange={(event) =>
                setUrgencyLevel(event.target.value as IssueUrgencyLevel)
              }
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            >
              <option value="">Select urgency</option>
              {urgencyOptions.map((urgency) => (
                <option key={urgency.value} value={urgency.value}>
                  {urgency.label} - {urgency.hint}
                </option>
              ))}
            </select>
          </div>
        </div>

        <label className="grid gap-1.5">
          <span className="flex items-center justify-between gap-3 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Short public summary
            <span className="text-[10px] normal-case tracking-normal text-muted-foreground">
              {shortSummary.trim().length}/220
            </span>
          </span>
          <textarea
            value={shortSummary}
            onChange={(event) => setShortSummary(event.target.value)}
            rows={3}
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Detailed room context
          </span>
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={4}
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <div className="grid gap-4 lg:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Why now?
            </span>
            <textarea
              value={whyNow}
              onChange={(event) => setWhyNow(event.target.value)}
              rows={3}
              className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Public-interest reason
            </span>
            <textarea
              value={publicInterestReason}
              onChange={(event) => setPublicInterestReason(event.target.value)}
              rows={3}
              className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <section className="rounded-xl bg-background/60 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Impact
          </h4>
          <div className="mt-3 flex flex-wrap gap-2">
            {affectedGroupOptions.map((option) => {
              const selected = affectedGroups.includes(option.value);
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() =>
                    setAffectedGroups((current) =>
                      toggleCaseListValue(current, option.value),
                    )
                  }
                  className={cn(
                    "rounded-lg px-2.5 py-1.5 text-xs font-bold ring-1 transition",
                    selected
                      ? "bg-brand text-primary-foreground ring-brand"
                      : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                  )}
                >
                  {option.label}
                </button>
              );
            })}
          </div>
          <div className="mt-3 grid gap-3 lg:grid-cols-2">
            <label className="grid gap-1.5">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Count, area, or scope affected
              </span>
              <textarea
                value={affectedScope}
                onChange={(event) => setAffectedScope(event.target.value)}
                rows={3}
                className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
            <div className="space-y-3">
              <label className="grid gap-1.5">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Since when?
                </span>
                <input
                  value={impactStartedAt}
                  onChange={(event) => setImpactStartedAt(event.target.value)}
                  className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
              <label className="flex items-center justify-between gap-3 rounded-lg bg-background px-3 py-3 ring-1 ring-border/25">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Recurring issue
                </span>
                <input
                  type="checkbox"
                  checked={isRecurring}
                  onChange={(event) => setIsRecurring(event.target.checked)}
                  className="size-4 accent-brand"
                />
              </label>
            </div>
          </div>
        </section>

        <section className="grid gap-4 rounded-xl bg-background/60 p-3 ring-1 ring-border/20 dark:ring-white/8 lg:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Who should respond?
            </span>
            <textarea
              value={responsibleParties}
              onChange={(event) => setResponsibleParties(event.target.value)}
              rows={4}
              placeholder="One department, authority, contractor, or unknown per line."
              className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <div className="space-y-3">
            <label className="grid gap-1.5">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Previous complaint / reference
              </span>
              <input
                value={priorComplaintReference}
                onChange={(event) => setPriorComplaintReference(event.target.value)}
                className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
            <label className="grid gap-1.5">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Official document note
              </span>
              <textarea
                value={officialDocumentNote}
                onChange={(event) => setOfficialDocumentNote(event.target.value)}
                rows={3}
                className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
          </div>
        </section>

        <section className="rounded-xl bg-background/60 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <h4 className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Desired action
          </h4>
          <div className="mt-3 flex flex-wrap gap-2">
            {desiredOutcomeOptions.map((option) => {
              const selected = desiredOutcomes.includes(option.value);
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() =>
                    setDesiredOutcomes((current) =>
                      toggleCaseListValue(current, option.value),
                    )
                  }
                  className={cn(
                    "rounded-lg px-2.5 py-1.5 text-xs font-bold ring-1 transition",
                    selected
                      ? "bg-brand text-primary-foreground ring-brand"
                      : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                  )}
                >
                  {option.label}
                </button>
              );
            })}
          </div>
          <label className="mt-3 grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              First public action
            </span>
            <textarea
              value={firstPublicAction}
              onChange={(event) => setFirstPublicAction(event.target.value)}
              rows={3}
              className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </section>

        <div className="grid items-start gap-4 lg:grid-cols-2">
          <div className="grid gap-2 self-start">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Category
            </span>
            <select
              value={selectedTopic}
              onChange={(event) => setSelectedTopic(event.target.value)}
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            >
              {issueTopicOptions.map((topic) => (
                <option key={topic.value} value={topic.value}>
                  {topic.label} - {topic.hint}
                </option>
              ))}
            </select>
            {selectedTopic === "other" ? (
              <label className="grid gap-1.5">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Category name
                </span>
                <input
                  value={customTopic}
                  onChange={(event) => setCustomTopic(event.target.value)}
                  placeholder="Example: electricity, housing, public transport"
                  className="h-10 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            ) : null}
          </div>

          <div className="grid gap-2 self-start">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Scope
            </span>
            <select
              value={selectedScope}
              onChange={(event) => setSelectedScope(event.target.value)}
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            >
              {issueScopeOptions.map((scope) => (
                <option key={scope.label} value={scope.label}>
                  {scope.label} - {scope.hint}
                </option>
              ))}
            </select>
          </div>
        </div>

        <section className="rounded-xl bg-background p-3 ring-1 ring-border/25 dark:ring-white/8">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-bold">Help needed</h4>
              <p className="mt-0.5 text-xs font-medium text-muted-foreground">
                These requests stay hidden until a moderator approves them.
              </p>
            </div>
            <span className="rounded-full bg-muted px-2 py-1 text-[10px] font-bold uppercase tracking-[0.12em] text-muted-foreground">
              Optional
            </span>
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            {issueHelpOptions.map((option) => {
              const selected = selectedHelpTypes.includes(option.value);

              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() =>
                    setSelectedHelpTypes((current) =>
                      toggleIssueHelpType(current, option.value),
                    )
                  }
                  className={cn(
                    "inline-flex items-center gap-2 rounded-lg px-3 py-2 text-left text-xs font-bold ring-1 transition",
                    selected
                      ? "bg-brand/14 text-brand ring-brand/30"
                      : "bg-muted/20 text-muted-foreground ring-border/25 hover:bg-muted/40 hover:text-foreground",
                  )}
                >
                  <Icon
                    icon={selected ? "material-symbols:check-circle-rounded" : "material-symbols:add-circle-outline-rounded"}
                    className="size-4 shrink-0"
                    aria-hidden="true"
                  />
                  {option.label}
                </button>
              );
            })}
          </div>
        </section>

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Place
          </span>
          <input
            value={location}
            onChange={(event) => setLocation(event.target.value)}
            className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <div className="grid gap-4 lg:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              State
            </span>
            <input
              value={state}
              onChange={(event) => setState(event.target.value)}
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              District
            </span>
            <input
              value={district}
              onChange={(event) => setDistrict(event.target.value)}
              className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <IssueLocationPicker value={coordinates} onChange={setCoordinates} />

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Evidence note
          </span>
          <textarea
            value={evidenceNote}
            onChange={(event) => setEvidenceNote(event.target.value)}
            rows={3}
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Source links
          </span>
          <textarea
            value={supportingLinks}
            onChange={(event) => setSupportingLinks(event.target.value)}
            rows={3}
            placeholder="One link per line."
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <IssueBylineChoice
          showCreatorName={
            roomPolicies.creator_identity_policy === "show_creator" &&
            showCreatorName
          }
          userName="your name"
          description={
            ownershipMode === "personal_issue"
              ? "Personal cases hide your identity publicly by default. Moderators can still review ownership context."
              : "Public issue rooms can keep your identity hidden while the record remains visible after approval."
          }
          onChange={(nextValue) => {
            setShowCreatorName(nextValue);
            setRoomPolicies((current) => ({
              ...current,
              creator_identity_policy: nextValue
                ? "show_creator"
                : "hide_creator_publicly",
            }));
          }}
        />
      </div>

      <div className="mt-4 flex flex-wrap justify-end gap-2">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button
          type="submit"
          disabled={isSaving}
          className="bg-brand text-primary-foreground hover:bg-brand/90"
        >
          <Icon
            icon={
              isSaving
                ? "material-symbols:progress-activity"
                : "material-symbols:save-rounded"
            }
            className={cn("size-4", isSaving && "animate-spin")}
            aria-hidden="true"
          />
          {isSaving ? "Saving" : "Save edit"}
        </Button>
      </div>
    </form>
  );
}

function StatusBadge({ status }: { status: IssueRequestStatus }) {
  const meta = statusMeta[status];

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-black ring-1",
        meta.className,
      )}
    >
      <Icon icon={meta.icon} className="size-3.5" aria-hidden="true" />
      {meta.label}
    </span>
  );
}

function duplicateLabel(status: DuplicateCheckStatus) {
  if (status === "possible_duplicate") return "Possible duplicate";
  if (status === "clear") return "Clear";
  return "Not checked";
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function listToTextarea(values: string[] | null | undefined) {
  return (values ?? []).filter(Boolean).join("\n");
}

function splitTextareaList(value: string) {
  return value
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}
