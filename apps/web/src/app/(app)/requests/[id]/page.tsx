"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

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
import {
  issueScopeOptions,
  issueTopicOptions,
  normalizeCustomIssueTopic,
} from "@/lib/issue-taxonomy";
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
  const { user } = useCurrentCroxUser();
  const [request, setRequest] = useState<IssueRequest | null>(null);
  const [reviewReason, setReviewReason] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [actionStatus, setActionStatus] = useState<"approved" | "rejected" | null>(
    null,
  );
  const [isEditing, setIsEditing] = useState(false);
  const [isSavingEdit, setIsSavingEdit] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const canReview = can(user, "issue_request:review_issue_request");

  async function loadRequest({ showLoading = true }: { showLoading?: boolean } = {}) {
    if (showLoading) setIsLoading(true);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const nextRequest = await getIssueRequest(params.id, getToken);
      setRequest(nextRequest);
      setReviewReason(nextRequest.review_reason ?? "");
      setIsEditing(false);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Issue request could not be loaded.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadRequest({ showLoading: false });
    }, 0);

    return () => window.clearTimeout(timeoutId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.id]);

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
      const updatedRequest = await reviewIssueRequest(
        params.id,
        { status, review_reason: reason },
        getToken,
      );
      setRequest(updatedRequest);
      setReviewReason(updatedRequest.review_reason ?? "");
      setStatusMessage(
        updatedRequest.pending_update_created_at === null
          ? "Review decision saved. Public room is up to date."
          : "Review decision saved.",
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Review decision could not be saved.",
      );
    } finally {
      setActionStatus(null);
    }
  }

  async function submitEdit(payload: IssueRequestCreatePayload) {
    setIsSavingEdit(true);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedRequest = await updateIssueRequest(params.id, payload, getToken);
      setRequest(updatedRequest);
      setReviewReason(updatedRequest.review_reason ?? "");
      setIsEditing(false);
      setStatusMessage(
        updatedRequest.pending_update_created_at
          ? "Edit saved for moderator approval. The public issue room is unchanged for now."
          : "Request updated.",
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Issue request could not be updated.",
      );
    } finally {
      setIsSavingEdit(false);
    }
  }

  async function deleteRequest() {
    if (!request) return;
    const confirmed = window.confirm(
      "Delete this issue request and its attached files from review? This cannot be undone.",
    );
    if (!confirmed) return;

    setIsDeleting(true);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      await deleteIssueRequest(request.id, getToken);
      router.push("/requests");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Issue request could not be deleted.",
      );
    } finally {
      setIsDeleting(false);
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
        {errorMessage ? (
          <div className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => void loadRequest()}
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
            isDeleting={isDeleting}
            isEditing={isEditing}
            isSavingEdit={isSavingEdit}
            request={request}
            reviewReason={reviewReason}
            onCancelEdit={() => setIsEditing(false)}
            onDelete={() => void deleteRequest()}
            onEdit={() => setIsEditing(true)}
            onEditSubmit={(payload) => void submitEdit(payload)}
            onReasonChange={setReviewReason}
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
            </div>
            <h2 className="mt-3 text-xl font-black leading-7">{request.title}</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-muted-foreground">
              {request.description}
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
            <h3 className="text-sm font-bold">Evidence note</h3>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
              {request.evidence_note || "No evidence note was added."}
            </p>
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

function PendingUpdateSummary({ request }: { request: IssueRequest }) {
  const rows = [
    ["Title", request.title, request.pending_title],
    ["Topic", request.topic, request.pending_topic],
    ["Scope", request.scope, request.pending_scope],
    ["Location", request.location, request.pending_location],
    ["Description", request.description, request.pending_description],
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
  const [selectedTopic, setSelectedTopic] = useState(knownTopic?.value ?? "other");
  const [customTopic, setCustomTopic] = useState(knownTopic ? "" : initialTopic);
  const [selectedScope, setSelectedScope] = useState(
    request.pending_scope ?? request.scope,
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

  function submitEdit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);

    if (title.trim().length < 8) {
      setFormError("Add a clearer issue title.");
      return;
    }

    if (description.trim().length < 20) {
      setFormError("Add a few more facts for moderators.");
      return;
    }

    if (location.trim().length < 2) {
      setFormError("Add the place name.");
      return;
    }

    if (!coordinates) {
      setFormError("Choose the issue location on the map.");
      return;
    }

    const topic =
      selectedTopic === "other"
        ? normalizeCustomIssueTopic(customTopic)
        : selectedTopic;
    if (selectedTopic === "other" && topic.length < 2) {
      setFormError("Name the category for this issue.");
      return;
    }

    onSubmit({
      title: title.trim(),
      description: description.trim(),
      topic,
      scope: selectedScope,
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
        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Issue title
          </span>
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Facts for review
          </span>
          <textarea
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={4}
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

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

        <IssueLocationPicker value={coordinates} onChange={setCoordinates} />

        <label className="grid gap-1.5">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Evidence note or source link
          </span>
          <textarea
            value={evidenceNote}
            onChange={(event) => setEvidenceNote(event.target.value)}
            rows={3}
            className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
          />
        </label>

        <IssueBylineChoice
          showCreatorName={showCreatorName}
          userName="your name"
          onChange={setShowCreatorName}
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
