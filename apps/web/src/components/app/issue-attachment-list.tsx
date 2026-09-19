"use client";

/* eslint-disable @next/next/no-img-element -- Signed attachment URLs are temporary storage URLs, not stable Next image sources. */
import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";

import {
  IssueAttachmentControls,
  type SelectedIssueAttachment,
} from "@/components/app/issue-attachment-controls";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  approveIssueRequestAttachmentRemoval,
  cancelIssueRequestAttachment,
  createIssueRequestAttachmentDownloadUrl,
  denyIssueRequestAttachmentRemoval,
  forceRemoveIssueRequestAttachment,
  hideIssueRequestAttachment,
  IssueRequestApiError,
  listIssueRequestAttachments,
  requestIssueRequestAttachmentRemoval,
  restoreIssueRequestAttachment,
  reviewIssueRequestAttachment,
  type EvidenceAction,
  type IssueRequestAttachment,
  type IssueRequestEvidenceReasonCode,
  type IssueRequestEvidenceType,
  updateIssueRequestAttachment,
  uploadIssueRequestAttachment,
  uploadIssueRequestAttachmentReplacement,
} from "@/lib/crox-issue-requests";
import { croxQueryKeys } from "@/lib/crox-query-keys";

const EMPTY_ATTACHMENTS: IssueRequestAttachment[] = [];

const EVIDENCE_TYPE_OPTIONS: Array<{
  value: IssueRequestEvidenceType;
  label: string;
}> = [
  { value: "official_document", label: "Official document" },
  { value: "government_link", label: "Government link" },
  { value: "news_article", label: "News article" },
  { value: "photo", label: "Photo" },
  { value: "video", label: "Video" },
  { value: "user_statement", label: "User statement" },
  { value: "complaint_reference", label: "Complaint reference" },
  { value: "court_order", label: "Court order" },
  { value: "notice", label: "Notice" },
  { value: "receipt", label: "Receipt" },
  { value: "other", label: "Other" },
];

const REASON_CODE_OPTIONS: Array<{
  value: IssueRequestEvidenceReasonCode;
  label: string;
}> = [
  { value: "privacy_risk", label: "Privacy risk" },
  { value: "personal_information", label: "Personal information" },
  { value: "wrong_document", label: "Wrong document" },
  { value: "duplicate_evidence", label: "Duplicate evidence" },
  { value: "misleading_context", label: "Misleading context" },
  { value: "copyright_complaint", label: "Copyright complaint" },
  { value: "illegal_content", label: "Illegal content" },
  { value: "abusive_content", label: "Abusive content" },
  { value: "irrelevant_evidence", label: "Irrelevant evidence" },
  { value: "fabricated_or_unverifiable", label: "Fabricated or unverifiable" },
  { value: "safety_risk", label: "Safety risk" },
  { value: "user_requested_removal", label: "User requested removal" },
];

type EvidenceActionDialogState =
  | { type: "edit"; attachment: IssueRequestAttachment }
  | { type: "cancel"; attachment: IssueRequestAttachment }
  | { type: "replace"; attachment: IssueRequestAttachment }
  | { type: "reject"; attachment: IssueRequestAttachment }
  | { type: "hide"; attachment: IssueRequestAttachment }
  | { type: "request_removal"; attachment: IssueRequestAttachment }
  | { type: "approve_removal"; attachment: IssueRequestAttachment }
  | { type: "deny_removal"; attachment: IssueRequestAttachment }
  | { type: "restore"; attachment: IssueRequestAttachment }
  | { type: "force_remove"; attachment: IssueRequestAttachment };

type RequestPostPreview = {
  title: string;
  description: string;
  topic: string;
  scope: string;
  location: string;
  evidenceNote: string;
  statusLabel: string;
};

export type IssueAttachmentSummary = {
  total: number;
  reviewableImages: number;
  approvedImages: number;
  submittedImages: number;
  videos: number;
  otherFiles: number;
};

export function IssueAttachmentList({
  canReview = false,
  canUpload = false,
  issueRequestId,
  reviewReason = "",
  onReviewed,
  onSummaryChange,
  requestPreview,
}: {
  canReview?: boolean;
  canUpload?: boolean;
  issueRequestId: string;
  reviewReason?: string;
  onReviewed?: () => void;
  onSummaryChange?: (summary: IssueAttachmentSummary) => void;
  requestPreview?: RequestPostPreview;
}) {
  const { getToken } = useAuth();
  const queryClient = useQueryClient();
  const [selectedFiles, setSelectedFiles] = useState<SelectedIssueAttachment[]>([]);
  const [uploadEvidenceType, setUploadEvidenceType] =
    useState<IssueRequestEvidenceType>("other");
  const [previewUrls, setPreviewUrls] = useState<Record<string, string>>({});
  const [activePreview, setActivePreview] = useState<{
    attachment: IssueRequestAttachment;
    url: string;
  } | null>(null);
  const [activeAction, setActiveAction] = useState<EvidenceActionDialogState | null>(null);
  const [actionEvidenceType, setActionEvidenceType] =
    useState<IssueRequestEvidenceType>("other");
  const [actionReasonCode, setActionReasonCode] =
    useState<IssueRequestEvidenceReasonCode>("user_requested_removal");
  const [actionPublicReason, setActionPublicReason] = useState("");
  const [actionInternalReason, setActionInternalReason] = useState("");
  const [replacementFile, setReplacementFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [reviewingAttachmentId, setReviewingAttachmentId] = useState<string | null>(null);
  const [mutatingAction, setMutatingAction] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [openingId, setOpeningId] = useState<string | null>(null);
  const attachmentsQuery = useQuery({
    queryKey: croxQueryKeys.issueRequests.attachments(issueRequestId),
    queryFn: () => listIssueRequestAttachments(issueRequestId, getToken),
    enabled: Boolean(issueRequestId),
  });
  const attachments = attachmentsQuery.data ?? EMPTY_ATTACHMENTS;
  const isLoading = attachmentsQuery.isLoading;
  const queryErrorMessage =
    attachmentsQuery.error instanceof Error
      ? attachmentsQuery.error.message
      : attachmentsQuery.error
        ? "Attachments could not be loaded."
        : null;
  const attachmentSummary = useMemo<IssueAttachmentSummary>(() => {
    const reviewableImages = attachments.filter(
      (attachment) =>
        attachment.attachment_type === "image" &&
        (attachment.status === "pending_review" || attachment.status === "approved"),
    );
    return {
      total: attachments.length,
      reviewableImages: reviewableImages.length,
      approvedImages: attachments.filter(
        (attachment) =>
          attachment.attachment_type === "image" &&
          attachment.status === "approved",
      ).length,
      submittedImages: attachments.filter(
        (attachment) =>
          attachment.attachment_type === "image" &&
          attachment.status === "pending_review",
      ).length,
      videos: attachments.filter((attachment) => attachment.attachment_type === "video")
        .length,
      otherFiles: attachments.filter(
        (attachment) =>
          attachment.attachment_type !== "image" &&
          attachment.attachment_type !== "video",
      ).length,
    };
  }, [attachments]);

  async function refetchAttachments() {
    const result = await attachmentsQuery.refetch();
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.detail(issueRequestId),
    });
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.reviewers(),
    });
    await queryClient.invalidateQueries({
      queryKey: croxQueryKeys.issueRequests.all,
    });
    return result.data ?? [];
  }

  useEffect(() => {
    if (!isLoading) {
      onSummaryChange?.(attachmentSummary);
    }
  }, [attachmentSummary, isLoading, onSummaryChange]);

  useEffect(() => {
    return () => {
      selectedFiles.forEach((attachment) => {
        if (attachment.previewUrl) URL.revokeObjectURL(attachment.previewUrl);
      });
    };
  }, [selectedFiles]);

  useEffect(() => {
    const imageAttachments = attachments.filter(
      (attachment) =>
        attachment.attachment_type === "image" && !previewUrls[attachment.id],
    );
    if (imageAttachments.length === 0) return;

    let isCurrent = true;

    async function loadImagePreviews() {
      const nextEntries = await Promise.all(
        imageAttachments.map(async (attachment) => {
          try {
            const { download_url } = await createIssueRequestAttachmentDownloadUrl(
              issueRequestId,
              attachment.id,
              getToken,
            );
            return [attachment.id, download_url] as const;
          } catch {
            return null;
          }
        }),
      );

      if (!isCurrent) return;
      setPreviewUrls((current) => ({
        ...current,
        ...Object.fromEntries(nextEntries.filter((entry) => entry !== null)),
      }));
    }

    void loadImagePreviews();
    return () => {
      isCurrent = false;
    };
  }, [attachments, getToken, issueRequestId, previewUrls]);

  async function previewAttachment(attachment: IssueRequestAttachment) {
    setOpeningId(attachment.id);
    setErrorMessage(null);
    try {
      const existingUrl = previewUrls[attachment.id];
      const url =
        existingUrl ??
        (
          await createIssueRequestAttachmentDownloadUrl(
            issueRequestId,
            attachment.id,
            getToken,
          )
        ).download_url;
      setPreviewUrls((current) => ({ ...current, [attachment.id]: url }));
      setActivePreview({ attachment, url });
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Attachment could not be previewed.",
      );
    } finally {
      setOpeningId(null);
    }
  }

  async function uploadSelectedFiles() {
    if (selectedFiles.length === 0) return;

    setIsUploading(true);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const uploadedAttachments: IssueRequestAttachment[] = [];
      for (const attachment of selectedFiles) {
        uploadedAttachments.push(
          await uploadIssueRequestAttachment(
            issueRequestId,
            attachment.file,
            getToken,
            { evidenceType: uploadEvidenceType },
          ),
        );
      }
      selectedFiles.forEach((attachment) => {
        if (attachment.previewUrl) URL.revokeObjectURL(attachment.previewUrl);
      });
      setSelectedFiles([]);
      setStatusMessage("Evidence submitted for moderator approval.");
      await refetchAttachments();
      const previewableAttachment =
        uploadedAttachments.find((attachment) => canPreviewInline(attachment)) ??
        uploadedAttachments[0];
      if (previewableAttachment) {
        await previewAttachment(previewableAttachment);
      }
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Attachment could not be uploaded.",
      );
    } finally {
      setIsUploading(false);
    }
  }

  async function reviewAttachment(
    attachment: IssueRequestAttachment,
    status: "approved" | "rejected",
  ) {
    setReviewingAttachmentId(attachment.id);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      await reviewIssueRequestAttachment(
        issueRequestId,
        attachment.id,
        {
          status,
          review_reason:
            reviewReason.trim() ||
            (status === "approved"
              ? "Evidence approved."
              : "Evidence rejected by moderator."),
        },
        getToken,
      );
      setStatusMessage(
        status === "approved"
          ? "Evidence approved for public view."
          : "Evidence rejected.",
      );
      await refetchAttachments();
      onReviewed?.();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Evidence review could not be saved.",
      );
    } finally {
      setReviewingAttachmentId(null);
    }
  }

  function openEvidenceAction(action: EvidenceActionDialogState) {
    setErrorMessage(null);
    setStatusMessage(null);
    setActionEvidenceType(action.attachment.evidence_type);
    setActionPublicReason("");
    setActionInternalReason("");
    setActionReasonCode(defaultReasonCodeForAction(action.type));
    setReplacementFile(null);
    setActiveAction(action);
  }

  async function completeEvidenceAction() {
    if (!activeAction) return;

    const { attachment, type } = activeAction;
    const mutationKey = `${type}:${attachment.id}`;
    setMutatingAction(mutationKey);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      if (type === "edit") {
        await updateIssueRequestAttachment(
          issueRequestId,
          attachment.id,
          { evidence_type: actionEvidenceType },
          getToken,
        );
        setStatusMessage("Evidence type updated.");
      }

      if (type === "cancel") {
        await cancelIssueRequestAttachment(issueRequestId, attachment.id, getToken);
        setStatusMessage("Evidence submission cancelled.");
      }

      if (type === "replace") {
        if (!replacementFile) {
          setErrorMessage("Select a replacement file.");
          return;
        }
        await uploadIssueRequestAttachmentReplacement(
          issueRequestId,
          attachment.id,
          replacementFile,
          actionEvidenceType,
          getToken,
        );
        setStatusMessage("Replacement evidence submitted for review.");
      }

      if (type === "reject") {
        await reviewIssueRequestAttachment(
          issueRequestId,
          attachment.id,
          {
            status: "rejected",
            review_reason: actionPublicReason.trim(),
          },
          getToken,
        );
        setStatusMessage("Evidence rejected.");
        onReviewed?.();
      }

      if (type === "hide") {
        await hideIssueRequestAttachment(
          issueRequestId,
          attachment.id,
          {
            reason_code: actionReasonCode,
            internal_reason: actionInternalReason.trim(),
            public_reason: actionPublicReason.trim() || undefined,
          },
          getToken,
        );
        setStatusMessage("Evidence hidden.");
        onReviewed?.();
      }

      if (type === "request_removal") {
        await requestIssueRequestAttachmentRemoval(
          issueRequestId,
          attachment.id,
          {
            reason_code: actionReasonCode,
            public_reason: actionPublicReason.trim(),
          },
          getToken,
        );
        setStatusMessage("Removal request submitted.");
      }

      if (type === "approve_removal") {
        await approveIssueRequestAttachmentRemoval(
          issueRequestId,
          attachment.id,
          {
            reason_code: actionReasonCode,
            public_reason: actionPublicReason.trim(),
          },
          getToken,
        );
        setStatusMessage("Removal approved.");
        onReviewed?.();
      }

      if (type === "deny_removal") {
        await denyIssueRequestAttachmentRemoval(
          issueRequestId,
          attachment.id,
          { public_reason: actionPublicReason.trim() },
          getToken,
        );
        setStatusMessage("Removal request denied.");
        onReviewed?.();
      }

      if (type === "restore") {
        await restoreIssueRequestAttachment(
          issueRequestId,
          attachment.id,
          {
            internal_reason: actionInternalReason.trim(),
            public_reason: actionPublicReason.trim() || undefined,
          },
          getToken,
        );
        setStatusMessage("Evidence restored.");
        onReviewed?.();
      }

      if (type === "force_remove") {
        await forceRemoveIssueRequestAttachment(
          issueRequestId,
          attachment.id,
          {
            reason_code: actionReasonCode,
            internal_reason: actionInternalReason.trim(),
            public_reason: actionPublicReason.trim() || undefined,
          },
          getToken,
        );
        setStatusMessage("Evidence force removed.");
        onReviewed?.();
      }

      setActiveAction(null);
      await refetchAttachments();
    } catch (error) {
      setErrorMessage(messageForMutationError(error));
      if (error instanceof IssueRequestApiError && [403, 404, 409].includes(error.status)) {
        await refetchAttachments();
      }
    } finally {
      setMutatingAction(null);
    }
  }

  return (
    <section className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-bold">Evidence files</h3>
        {isLoading ? (
          <Icon
            icon="material-symbols:progress-activity"
            className="size-4 animate-spin text-brand"
            aria-hidden="true"
          />
        ) : null}
      </div>

      {errorMessage || queryErrorMessage ? (
        <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
          {errorMessage ?? queryErrorMessage}
        </p>
      ) : null}

      {statusMessage ? (
        <p className="mt-3 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
          {statusMessage}
        </p>
      ) : null}

      {canUpload ? (
        <div className="mt-3 rounded-lg bg-background/50 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <label className="mb-3 block text-xs font-bold text-muted-foreground">
            Evidence type
            <select
              value={uploadEvidenceType}
              onChange={(event) =>
                setUploadEvidenceType(event.target.value as IssueRequestEvidenceType)
              }
              className="mt-1 h-9 w-full rounded-lg border border-border/40 bg-background px-3 text-sm font-semibold text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {EVIDENCE_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          <IssueAttachmentControls
            compact
            disabled={isUploading}
            files={selectedFiles}
            onFilesChange={setSelectedFiles}
          />
          {selectedFiles.length > 0 ? (
            <StagedPostPreview
              requestPreview={requestPreview}
              selectedFile={selectedFiles[0]}
              url={selectedFiles[0].previewUrl}
              extraCount={selectedFiles.length - 1}
            />
          ) : null}
          {selectedFiles.length > 0 ? (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs font-semibold text-muted-foreground">
                Review the post preview, then submit the evidence for moderator approval.
              </p>
              <Button
                type="button"
                size="sm"
                disabled={isUploading}
                onClick={() => void uploadSelectedFiles()}
                className="bg-brand text-primary-foreground hover:bg-brand/90"
              >
                <Icon
                  icon={
                    isUploading
                      ? "material-symbols:progress-activity"
                      : "material-symbols:approval-delegation-rounded"
                  }
                  className={isUploading ? "size-4 animate-spin" : "size-4"}
                  aria-hidden="true"
                />
                {isUploading ? "Submitting" : "Submit for approval"}
              </Button>
            </div>
          ) : null}
          <p className="mt-2 text-xs font-medium text-muted-foreground">
            New files are attached to the request for moderators. They are not
            published directly to the public feed.
          </p>
        </div>
      ) : null}

      {canReview && !isLoading ? (
        <div className="mt-3 grid gap-2 rounded-lg bg-background/50 p-3 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8 sm:grid-cols-3">
          <span>
            <span className="block text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
              Reviewable images
            </span>
            <span className="mt-1 block text-sm font-black text-foreground">
              {attachmentSummary.reviewableImages}/2
            </span>
          </span>
          <span>
            <span className="block text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
              Videos
            </span>
            <span className="mt-1 block text-sm font-black text-foreground">
              {attachmentSummary.videos}
            </span>
          </span>
          <span>
            <span className="block text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
              Total files
            </span>
            <span className="mt-1 block text-sm font-black text-foreground">
              {attachmentSummary.total}
            </span>
          </span>
        </div>
      ) : null}

      {isLoading ? (
        <div className="mt-3 space-y-2">
          <Skeleton className="h-14" />
          <Skeleton className="h-14" />
        </div>
      ) : null}

      {!isLoading && attachments.length === 0 ? (
        <p className="mt-3 text-sm text-muted-foreground">
          No evidence files have been attached yet.
        </p>
      ) : null}

      {attachments.length > 0 ? (
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {attachments.map((attachment) => (
            <div
              key={attachment.id}
              className="min-w-0 rounded-lg bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8"
            >
              <EvidenceItem
                attachment={attachment}
                isOpening={openingId === attachment.id}
                isMutating={
                  reviewingAttachmentId === attachment.id ||
                  (mutatingAction?.endsWith(`:${attachment.id}`) ?? false)
                }
                previewUrl={previewUrls[attachment.id]}
                showReplacementAction={canUpload}
                onAction={openEvidenceAction}
                onApprove={() => void reviewAttachment(attachment, "approved")}
                onPreview={() => void previewAttachment(attachment)}
              />
            </div>
          ))}
        </div>
      ) : null}

      {activePreview ? (
        <AttachmentPreviewDialog
          attachment={activePreview.attachment}
          requestPreview={requestPreview}
          url={activePreview.url}
          onClose={() => setActivePreview(null)}
        />
      ) : null}

      {activeAction ? (
        <EvidenceActionDialog
          action={activeAction}
          evidenceType={actionEvidenceType}
          internalReason={actionInternalReason}
          isSubmitting={mutatingAction === `${activeAction.type}:${activeAction.attachment.id}`}
          publicReason={actionPublicReason}
          reasonCode={actionReasonCode}
          replacementFile={replacementFile}
          onClose={() => setActiveAction(null)}
          onEvidenceTypeChange={setActionEvidenceType}
          onInternalReasonChange={setActionInternalReason}
          onPublicReasonChange={setActionPublicReason}
          onReasonCodeChange={setActionReasonCode}
          onReplacementFileChange={setReplacementFile}
          onSubmit={() => void completeEvidenceAction()}
        />
      ) : null}
    </section>
  );
}

function EvidenceItem({
  attachment,
  isMutating,
  isOpening,
  onAction,
  onApprove,
  onPreview,
  previewUrl,
  showReplacementAction,
}: {
  attachment: IssueRequestAttachment;
  isMutating: boolean;
  isOpening: boolean;
  onAction: (action: EvidenceActionDialogState) => void;
  onApprove: () => void;
  onPreview: () => void;
  previewUrl?: string;
  showReplacementAction: boolean;
}) {
  const canView = hasEvidenceAction(attachment, "evidence.view");
  const canApprove = hasEvidenceAction(attachment, "evidence.approve");
  const canReject = hasEvidenceAction(attachment, "evidence.reject");
  const canHide = hasEvidenceAction(attachment, "evidence.hide");
  const canEdit = hasEvidenceAction(attachment, "evidence.edit_unapproved");
  const canCancel = hasEvidenceAction(attachment, "evidence.delete_unapproved");
  const canRequestRemoval = hasEvidenceAction(
    attachment,
    "evidence.request_removal",
  );
  const canApproveRemoval = hasEvidenceAction(
    attachment,
    "evidence.approve_removal",
  );
  const canDenyRemoval = hasEvidenceAction(attachment, "evidence.deny_removal");
  const canRestore = hasEvidenceAction(attachment, "evidence.restore");
  const canForceRemove = hasEvidenceAction(
    attachment,
    "evidence.emergency_remove",
  );
  const canReplace =
    showReplacementAction &&
    attachment.status === "rejected" &&
    attachment.visibility === "private";

  return (
    <div className="space-y-3">
      <button
        type="button"
        className="block w-full text-left disabled:cursor-not-allowed disabled:opacity-60"
        disabled={!canView || isOpening}
        onClick={onPreview}
      >
        {attachment.attachment_type === "image" && previewUrl ? (
          <img
            src={previewUrl}
            alt={attachment.file_name}
            className="mb-3 aspect-video w-full rounded-lg object-cover ring-1 ring-border/20"
          />
        ) : (
          <span className="mb-3 flex aspect-video w-full items-center justify-center rounded-lg bg-brand/10 text-brand ring-1 ring-brand/15">
            <Icon icon={iconForAttachment(attachment)} className="size-7" aria-hidden="true" />
          </span>
        )}
        <span className="flex min-w-0 items-start justify-between gap-2">
          <span className="min-w-0">
            <span className="block truncate text-xs font-bold">
              {attachment.file_name}
            </span>
            <span className="block truncate text-[11px] font-semibold text-muted-foreground">
              {evidenceTypeLabel(attachment.evidence_type)} · {attachment.content_type} ·{" "}
              {formatBytes(attachment.size_bytes)}
            </span>
            <span className="mt-2 flex flex-wrap items-center gap-1.5">
              <AttachmentStatusBadge status={attachment.status} />
              <AttachmentVisibilityBadge visibility={attachment.visibility} />
            </span>
          </span>
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-muted/45 px-2.5 py-1.5 text-xs font-bold text-muted-foreground">
            <Icon
              icon={
                isOpening
                  ? "material-symbols:progress-activity"
                  : canView
                    ? "material-symbols:visibility-rounded"
                    : "material-symbols:lock-rounded"
              }
              className={isOpening ? "size-4 animate-spin" : "size-4"}
              aria-hidden="true"
            />
            {canView ? "Preview" : "Locked"}
          </span>
        </span>
      </button>

      <EvidenceStateNote attachment={attachment} />

      {attachment.replaces_evidence_id ? (
        <p className="rounded-md bg-muted/45 px-2.5 py-2 text-xs font-medium text-muted-foreground">
          Replacement for previously rejected evidence.
        </p>
      ) : null}

      {attachment.review_reason && attachment.status === "rejected" ? (
        <p className="rounded-md bg-destructive/10 px-2.5 py-2 text-xs font-medium text-destructive">
          {attachment.review_reason}
        </p>
      ) : null}

      {attachment.public_reason && attachment.status !== "rejected" ? (
        <p className="rounded-md bg-muted/45 px-2.5 py-2 text-xs font-medium text-muted-foreground">
          {attachment.public_reason}
        </p>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {canEdit ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:edit-rounded"
            label="Edit type"
            onClick={() => onAction({ type: "edit", attachment })}
          />
        ) : null}
        {canCancel ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:delete-outline-rounded"
            label="Cancel"
            variant="secondary"
            onClick={() => onAction({ type: "cancel", attachment })}
          />
        ) : null}
        {canReplace ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:upload-file-rounded"
            label="Replace"
            onClick={() => onAction({ type: "replace", attachment })}
          />
        ) : null}
        {canApprove ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon={isMutating ? "material-symbols:progress-activity" : "material-symbols:check-rounded"}
            label="Approve"
            onClick={onApprove}
          />
        ) : null}
        {canReject ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:close-rounded"
            label="Reject"
            variant="secondary"
            onClick={() => onAction({ type: "reject", attachment })}
          />
        ) : null}
        {canHide ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:visibility-off-rounded"
            label="Hide"
            variant="secondary"
            onClick={() => onAction({ type: "hide", attachment })}
          />
        ) : null}
        {canRequestRemoval ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:flag-rounded"
            label="Request removal"
            variant="secondary"
            onClick={() => onAction({ type: "request_removal", attachment })}
          />
        ) : null}
        {canDenyRemoval ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:undo-rounded"
            label="Deny removal"
            variant="secondary"
            onClick={() => onAction({ type: "deny_removal", attachment })}
          />
        ) : null}
        {canApproveRemoval ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:archive-rounded"
            label="Approve removal"
            variant="secondary"
            onClick={() => onAction({ type: "approve_removal", attachment })}
          />
        ) : null}
        {canRestore ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:settings-backup-restore-rounded"
            label="Restore"
            onClick={() => onAction({ type: "restore", attachment })}
          />
        ) : null}
        {canForceRemove ? (
          <EvidenceActionButton
            disabled={isMutating}
            icon="material-symbols:gpp-bad-rounded"
            label="Force remove"
            variant="secondary"
            onClick={() => onAction({ type: "force_remove", attachment })}
          />
        ) : null}
      </div>
    </div>
  );
}

function EvidenceActionButton({
  disabled,
  icon,
  label,
  onClick,
  variant = "default",
}: {
  disabled?: boolean;
  icon: string;
  label: string;
  onClick: () => void;
  variant?: "default" | "secondary";
}) {
  return (
    <Button
      type="button"
      size="sm"
      variant={variant}
      disabled={disabled}
      onClick={onClick}
      className="h-8 text-xs"
    >
      <Icon
        icon={icon}
        className={icon.includes("progress") ? "size-3.5 animate-spin" : "size-3.5"}
        aria-hidden="true"
      />
      {label}
    </Button>
  );
}

function EvidenceActionDialog({
  action,
  evidenceType,
  internalReason,
  isSubmitting,
  publicReason,
  reasonCode,
  replacementFile,
  onClose,
  onEvidenceTypeChange,
  onInternalReasonChange,
  onPublicReasonChange,
  onReasonCodeChange,
  onReplacementFileChange,
  onSubmit,
}: {
  action: EvidenceActionDialogState;
  evidenceType: IssueRequestEvidenceType;
  internalReason: string;
  isSubmitting: boolean;
  publicReason: string;
  reasonCode: IssueRequestEvidenceReasonCode;
  replacementFile: File | null;
  onClose: () => void;
  onEvidenceTypeChange: (value: IssueRequestEvidenceType) => void;
  onInternalReasonChange: (value: string) => void;
  onPublicReasonChange: (value: string) => void;
  onReasonCodeChange: (value: IssueRequestEvidenceReasonCode) => void;
  onReplacementFileChange: (value: File | null) => void;
  onSubmit: () => void;
}) {
  const config = dialogConfigForAction(action.type);
  const requiresReasonCode = [
    "hide",
    "request_removal",
    "approve_removal",
    "force_remove",
  ].includes(action.type);
  const requiresPublicReason = [
    "request_removal",
    "approve_removal",
    "deny_removal",
    "reject",
  ].includes(action.type);
  const requiresInternalReason = ["hide", "restore", "force_remove"].includes(
    action.type,
  );
  const requiresFile = action.type === "replace";
  const canSubmit =
    !isSubmitting &&
    (!requiresPublicReason || publicReason.trim().length >= 5) &&
    (!requiresInternalReason || internalReason.trim().length >= 5) &&
    (!requiresFile || replacementFile !== null);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/85 p-4 backdrop-blur-sm">
      <form
        className="w-full max-w-lg rounded-xl bg-background p-4 shadow-xl ring-1 ring-border/35 dark:ring-white/10"
        onSubmit={(event) => {
          event.preventDefault();
          if (canSubmit) onSubmit();
        }}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-base font-bold">{config.title}</h3>
            <p className="mt-1 text-sm leading-6 text-muted-foreground">
              {config.description}
            </p>
          </div>
          <Button type="button" size="sm" variant="secondary" onClick={onClose}>
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
            Close
          </Button>
        </div>

        <div className="mt-4 rounded-lg bg-muted/30 p-3">
          <p className="truncate text-sm font-semibold">{action.attachment.file_name}</p>
          <p className="mt-1 text-xs font-medium text-muted-foreground">
            {evidenceTypeLabel(action.attachment.evidence_type)} ·{" "}
            {formatBytes(action.attachment.size_bytes)}
          </p>
        </div>

        {config.warning ? (
          <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
            {config.warning}
          </p>
        ) : null}

        {action.type === "edit" || action.type === "replace" ? (
          <label className="mt-4 block text-sm font-semibold">
            Evidence type
            <select
              value={evidenceType}
              onChange={(event) =>
                onEvidenceTypeChange(event.target.value as IssueRequestEvidenceType)
              }
              className="mt-1 h-10 w-full rounded-lg border border-border/40 bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {EVIDENCE_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        ) : null}

        {action.type === "replace" ? (
          <label className="mt-4 block text-sm font-semibold">
            Replacement file
            <input
              type="file"
              onChange={(event) =>
                onReplacementFileChange(event.target.files?.[0] ?? null)
              }
              className="mt-1 block w-full rounded-lg border border-border/40 bg-background px-3 py-2 text-sm file:mr-3 file:rounded-md file:border-0 file:bg-muted file:px-2.5 file:py-1.5 file:text-xs file:font-semibold"
            />
          </label>
        ) : null}

        {requiresReasonCode ? (
          <label className="mt-4 block text-sm font-semibold">
            Reason
            <select
              value={reasonCode}
              onChange={(event) =>
                onReasonCodeChange(event.target.value as IssueRequestEvidenceReasonCode)
              }
              className="mt-1 h-10 w-full rounded-lg border border-border/40 bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {REASON_CODE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        ) : null}

        {requiresPublicReason ? (
          <label className="mt-4 block text-sm font-semibold">
            Public explanation
            <textarea
              value={publicReason}
              onChange={(event) => onPublicReasonChange(event.target.value)}
              rows={4}
              className="mt-1 w-full rounded-lg border border-border/40 bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              placeholder="Write the explanation shown to the requester or public record."
            />
          </label>
        ) : null}

        {requiresInternalReason ? (
          <label className="mt-4 block text-sm font-semibold">
            Internal reason
            <textarea
              value={internalReason}
              onChange={(event) => onInternalReasonChange(event.target.value)}
              rows={4}
              className="mt-1 w-full rounded-lg border border-border/40 bg-background px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              placeholder="Visible only to authorized moderation surfaces."
            />
          </label>
        ) : null}

        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={!canSubmit}>
            {isSubmitting ? (
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            ) : (
              <Icon icon={config.icon} className="size-4" aria-hidden="true" />
            )}
            {isSubmitting ? "Saving" : config.submitLabel}
          </Button>
        </div>
      </form>
    </div>
  );
}

function StagedPostPreview({
  extraCount,
  requestPreview,
  selectedFile,
  url,
}: {
  extraCount: number;
  requestPreview?: RequestPostPreview;
  selectedFile: SelectedIssueAttachment;
  url?: string;
}) {
  const attachmentPreview = useMemo(
    () => ({
      attachment_type: attachmentTypeForFile(selectedFile.file),
      content_type: selectedFile.file.type || "application/octet-stream",
      file_name: selectedFile.file.name,
      size_bytes: selectedFile.file.size,
    }),
    [selectedFile.file],
  );

  return (
    <article className="mt-3 overflow-hidden rounded-xl bg-background ring-1 ring-border/25 dark:ring-white/8">
      <div className="p-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-amber-500/10 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-amber-700 ring-1 ring-amber-500/20 dark:text-amber-300">
            Pending evidence preview
          </span>
          <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
            {requestPreview?.topic ?? "Evidence"}
          </span>
          {requestPreview?.scope ? (
            <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
              {requestPreview.scope}
            </span>
          ) : null}
        </div>
        <h4 className="mt-3 font-serif text-xl font-semibold leading-tight">
          {requestPreview?.title ?? "Issue request"}
        </h4>
        {requestPreview?.location ? (
          <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
            <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
            {requestPreview.location}
          </p>
        ) : null}
        {requestPreview?.description ? (
          <p className="mt-3 line-clamp-3 text-sm leading-6 text-muted-foreground">
            {requestPreview.description}
          </p>
        ) : null}
      </div>

      <div className="border-y border-border/25 bg-muted/12 p-3 dark:border-white/8">
        <InlineAttachmentMedia
          attachmentType={attachmentPreview.attachment_type}
          contentType={attachmentPreview.content_type}
          fileName={attachmentPreview.file_name}
          url={url}
        />
      </div>

      <div className="p-3">
        <p className="truncate text-sm font-semibold">{selectedFile.file.name}</p>
        <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
          {selectedFile.file.type || "Unknown type"} · {formatBytes(selectedFile.file.size)}
          {extraCount > 0 ? ` · +${extraCount} more file${extraCount === 1 ? "" : "s"}` : ""}
        </p>
      </div>
    </article>
  );
}

function AttachmentPreviewDialog({
  attachment,
  requestPreview,
  url,
  onClose,
}: {
  attachment: IssueRequestAttachment;
  requestPreview?: RequestPostPreview;
  url: string;
  onClose: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/85 p-4 backdrop-blur-sm">
      <div className="w-full max-w-3xl overflow-hidden rounded-xl bg-background shadow-xl ring-1 ring-border/35 dark:ring-white/10">
        <div className="flex items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
          <div className="min-w-0">
            <h3 className="truncate text-sm font-bold">Post preview</h3>
            <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
              This is how the request can appear with this evidence attached.
            </p>
          </div>
          <Button type="button" size="sm" variant="secondary" onClick={onClose}>
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
            Close
          </Button>
        </div>
        <div className="max-h-[78vh] overflow-auto bg-muted/18 p-4">
          <article className="mx-auto overflow-hidden rounded-xl bg-background ring-1 ring-border/25 dark:ring-white/8">
            <div className="p-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-brand">
                  {requestPreview?.statusLabel ?? "Request preview"}
                </span>
                <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                  {requestPreview?.topic ?? "Evidence"}
                </span>
                {requestPreview?.scope ? (
                  <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
                    {requestPreview.scope}
                  </span>
                ) : null}
              </div>
              <h4 className="mt-3 font-serif text-2xl font-semibold leading-tight">
                {requestPreview?.title ?? attachment.file_name}
              </h4>
              {requestPreview?.location ? (
                <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
                  <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
                  {requestPreview.location}
                </p>
              ) : null}
              {requestPreview?.description ? (
                <p className="mt-3 text-sm leading-6 text-muted-foreground">
                  {requestPreview.description}
                </p>
              ) : null}
            </div>

            <div className="border-y border-border/25 bg-muted/12 p-3 dark:border-white/8">
              <InlineAttachmentMedia
                attachmentType={attachment.attachment_type}
                contentType={attachment.content_type}
                fileName={attachment.file_name}
                url={url}
              />
            </div>

            <div className="grid gap-3 p-4 sm:grid-cols-[1fr_auto] sm:items-end">
              <div className="min-w-0">
                <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Evidence
                </p>
                <p className="mt-1 truncate text-sm font-semibold">
                  {attachment.file_name}
                </p>
                <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
                  {attachment.content_type} · {formatBytes(attachment.size_bytes)}
                </p>
                {requestPreview?.evidenceNote ? (
                  <p className="mt-3 text-sm leading-6 text-muted-foreground">
                    {requestPreview.evidenceNote}
                  </p>
                ) : null}
              </div>
              <div className="flex gap-4 text-xs font-semibold text-muted-foreground">
                <span className="inline-flex items-center gap-1.5">
                  <Icon icon="material-symbols:favorite-outline-rounded" className="size-3.5" aria-hidden="true" />
                  0 support
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Icon icon="material-symbols:chat-bubble-outline-rounded" className="size-3.5" aria-hidden="true" />
                  0 discussion
                </span>
              </div>
            </div>
          </article>
        </div>
      </div>
    </div>
  );
}

function InlineAttachmentMedia({
  attachmentType,
  contentType,
  fileName,
  url,
}: {
  attachmentType: IssueRequestAttachment["attachment_type"];
  contentType: string;
  fileName: string;
  url?: string;
}) {
  if (!url) {
    return (
      <div className="flex aspect-video w-full items-center justify-center rounded-lg bg-brand/10 text-brand ring-1 ring-brand/15">
        <Icon icon="material-symbols:progress-activity" className="size-6 animate-spin" aria-hidden="true" />
      </div>
    );
  }

  if (attachmentType === "image") {
    return (
      <img
        src={url}
        alt={fileName}
        className="max-h-[52vh] w-full rounded-lg object-contain"
      />
    );
  }

  if (attachmentType === "video") {
    return (
      <video
        src={url}
        controls
        preload="metadata"
        className="max-h-[52vh] w-full rounded-lg bg-black"
      />
    );
  }

  if (attachmentType === "audio") {
    return (
      <div className="rounded-lg bg-background p-4 ring-1 ring-border/20 dark:ring-white/8">
        <audio src={url} controls className="w-full" />
      </div>
    );
  }

  if (contentType === "application/pdf") {
    return (
      <iframe
        src={url}
        title={fileName}
        className="h-[52vh] w-full rounded-lg bg-background"
      />
    );
  }

  return (
    <div className="rounded-lg bg-background p-6 text-center ring-1 ring-border/20 dark:ring-white/8">
      <Icon
        icon={iconForAttachmentType(attachmentType, contentType)}
        className="mx-auto size-8 text-brand"
        aria-hidden="true"
      />
      <h4 className="mt-3 text-sm font-bold">Attachment included</h4>
      <p className="mt-1 text-sm text-muted-foreground">
        This file is attached to the request for moderator review.
      </p>
    </div>
  );
}

function AttachmentStatusBadge({
  status,
}: {
  status: IssueRequestAttachment["status"];
}) {
  const label = statusLabel(status);
  const tone =
    status === "approved"
      ? "bg-brand/10 text-brand"
      : status === "rejected" || status === "removed"
        ? "bg-destructive/10 text-destructive"
        : status === "hidden"
          ? "bg-slate-500/10 text-slate-700 dark:text-slate-300"
          : status === "removal_requested"
            ? "bg-sky-500/10 text-sky-700 dark:text-sky-300"
            : "bg-amber-500/10 text-amber-700 dark:text-amber-300";
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] ${tone}`}>
      {label}
    </span>
  );
}

function AttachmentVisibilityBadge({
  visibility,
}: {
  visibility: IssueRequestAttachment["visibility"];
}) {
  const label =
    visibility === "public" ? "Public" : visibility === "hidden" ? "Hidden" : "Private";
  return (
    <span className="inline-flex rounded-full bg-muted px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
      {label}
    </span>
  );
}

function EvidenceStateNote({ attachment }: { attachment: IssueRequestAttachment }) {
  const text =
    attachment.status === "pending_review"
      ? "Waiting for review. This evidence is not public yet."
      : attachment.status === "approved"
        ? "Approved evidence is part of the public record."
        : attachment.status === "rejected"
          ? "Rejected evidence is preserved. A replacement creates a new item for review."
          : attachment.status === "removal_requested"
            ? "Removal requested. Public evidence may stay visible while the request is reviewed."
            : attachment.status === "hidden"
              ? "Hidden by moderation."
              : attachment.status === "removed"
                ? "Removed from public evidence."
                : "Cancelled before review.";

  return <p className="text-xs leading-5 text-muted-foreground">{text}</p>;
}

function hasEvidenceAction(
  attachment: IssueRequestAttachment,
  action: EvidenceAction,
) {
  return attachment.allowed_actions.includes(action);
}

function statusLabel(status: IssueRequestAttachment["status"]) {
  if (status === "pending_review") return "Pending review";
  if (status === "approved") return "Approved";
  if (status === "rejected") return "Rejected";
  if (status === "hidden") return "Hidden";
  if (status === "removal_requested") return "Removal requested";
  if (status === "removed") return "Removed";
  return "Cancelled";
}

function evidenceTypeLabel(type: IssueRequestEvidenceType) {
  return EVIDENCE_TYPE_OPTIONS.find((option) => option.value === type)?.label ?? "Other";
}

function defaultReasonCodeForAction(
  action: EvidenceActionDialogState["type"],
): IssueRequestEvidenceReasonCode {
  if (action === "request_removal" || action === "approve_removal") {
    return "user_requested_removal";
  }
  if (action === "force_remove") return "illegal_content";
  return "privacy_risk";
}

function dialogConfigForAction(action: EvidenceActionDialogState["type"]) {
  if (action === "edit") {
    return {
      title: "Edit evidence type",
      description: "Only the evidence type can be changed before review.",
      submitLabel: "Save type",
      icon: "material-symbols:save-rounded",
    };
  }
  if (action === "cancel") {
    return {
      title: "Cancel evidence submission",
      description: "This evidence will leave the active review flow.",
      submitLabel: "Cancel evidence",
      icon: "material-symbols:delete-outline-rounded",
      warning: "The file record is preserved for audit. The storage object is not deleted here.",
    };
  }
  if (action === "replace") {
    return {
      title: "Replace rejected evidence",
      description: "The rejected evidence stays preserved. The replacement becomes a new pending item.",
      submitLabel: "Submit replacement",
      icon: "material-symbols:upload-file-rounded",
    };
  }
  if (action === "reject") {
    return {
      title: "Reject evidence",
      description: "Provide the requester with a clear reason.",
      submitLabel: "Reject evidence",
      icon: "material-symbols:close-rounded",
    };
  }
  if (action === "hide") {
    return {
      title: "Hide evidence",
      description: "Hide evidence when it needs moderation review or contains urgent risk.",
      submitLabel: "Hide evidence",
      icon: "material-symbols:visibility-off-rounded",
    };
  }
  if (action === "request_removal") {
    return {
      title: "Request removal",
      description: "The evidence may remain public while moderators review the request.",
      submitLabel: "Request removal",
      icon: "material-symbols:flag-rounded",
    };
  }
  if (action === "approve_removal") {
    return {
      title: "Approve removal",
      description: "This removes the evidence from public view.",
      submitLabel: "Approve removal",
      icon: "material-symbols:archive-rounded",
      warning: "This is a moderation decision. The evidence row remains preserved.",
    };
  }
  if (action === "deny_removal") {
    return {
      title: "Deny removal",
      description: "The evidence returns to approved public status.",
      submitLabel: "Deny removal",
      icon: "material-symbols:undo-rounded",
    };
  }
  if (action === "restore") {
    return {
      title: "Restore evidence",
      description: "Restore only evidence the backend has marked eligible.",
      submitLabel: "Restore evidence",
      icon: "material-symbols:settings-backup-restore-rounded",
    };
  }
  return {
    title: "Force remove evidence",
    description: "Use this only for urgent admin removal.",
    submitLabel: "Force remove",
    icon: "material-symbols:gpp-bad-rounded",
    warning: "This is a final moderation action. The evidence will no longer be public.",
  };
}

function messageForMutationError(error: unknown) {
  if (error instanceof IssueRequestApiError) {
    if (error.status === 403) {
      return `${error.message} The evidence list has been refreshed.`;
    }
    if (error.status === 404) {
      return "This evidence or request is no longer available. The evidence list has been refreshed.";
    }
    if (error.status === 409) {
      return "This evidence changed while you were working. The latest state has been loaded.";
    }
    if (error.status === 422) {
      return error.message;
    }
    return error.message;
  }
  return error instanceof Error ? error.message : "Evidence action could not be completed.";
}

function canPreviewInline(attachment: IssueRequestAttachment) {
  return (
    attachment.attachment_type === "image" ||
    attachment.attachment_type === "video" ||
    attachment.attachment_type === "audio" ||
    attachment.content_type === "application/pdf"
  );
}

function iconForAttachment(attachment: IssueRequestAttachment) {
  return iconForAttachmentType(attachment.attachment_type, attachment.content_type);
}

function iconForAttachmentType(
  attachmentType: IssueRequestAttachment["attachment_type"],
  contentType: string,
) {
  if (attachmentType === "image") return "material-symbols:add-photo-alternate-rounded";
  if (attachmentType === "video") return "material-symbols:video-file-rounded";
  if (attachmentType === "audio") return "material-symbols:mic-rounded";
  if (contentType === "application/pdf") return "material-symbols:picture-as-pdf-rounded";
  return "material-symbols:description-rounded";
}

function attachmentTypeForFile(file: File): IssueRequestAttachment["attachment_type"] {
  if (file.type.startsWith("image/")) return "image";
  if (file.type.startsWith("video/")) return "video";
  if (file.type.startsWith("audio/")) return "audio";
  if (
    file.type === "application/pdf" ||
    file.type === "text/plain" ||
    file.type === "text/csv" ||
    file.type.includes("document") ||
    file.type.includes("spreadsheet")
  ) {
    return "document";
  }
  return "other";
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
