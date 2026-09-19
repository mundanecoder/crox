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
  createIssueRequestAttachmentDownloadUrl,
  listIssueRequestAttachments,
  reviewIssueRequestAttachment,
  type IssueRequestAttachment,
  uploadIssueRequestAttachment,
} from "@/lib/crox-issue-requests";
import { croxQueryKeys } from "@/lib/crox-query-keys";

const EMPTY_ATTACHMENTS: IssueRequestAttachment[] = [];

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
  const [previewUrls, setPreviewUrls] = useState<Record<string, string>>({});
  const [activePreview, setActivePreview] = useState<{
    attachment: IssueRequestAttachment;
    url: string;
  } | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [reviewingAttachmentId, setReviewingAttachmentId] = useState<string | null>(null);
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
        (attachment.status === "submitted" || attachment.status === "approved"),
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
          attachment.status === "submitted",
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
              <button
                type="button"
                className="block w-full text-left"
                disabled={openingId === attachment.id}
                onClick={() => void previewAttachment(attachment)}
              >
                {attachment.attachment_type === "image" && previewUrls[attachment.id] ? (
                  <img
                    src={previewUrls[attachment.id]}
                    alt={attachment.file_name}
                    className="mb-3 aspect-video w-full rounded-lg object-cover ring-1 ring-border/20"
                  />
                ) : (
                  <span className="mb-3 flex aspect-video w-full items-center justify-center rounded-lg bg-brand/10 text-brand ring-1 ring-brand/15">
                    <Icon icon={iconForAttachment(attachment)} className="size-7" aria-hidden="true" />
                  </span>
                )}
                <span className="flex min-w-0 items-center justify-between gap-2">
                  <span className="min-w-0">
                    <span className="block truncate text-xs font-bold">
                      {attachment.file_name}
                    </span>
                    <span className="block truncate text-[11px] font-semibold text-muted-foreground">
                      {attachment.content_type} · {formatBytes(attachment.size_bytes)}
                    </span>
                    <AttachmentStatusBadge status={attachment.status} />
                  </span>
                  <span className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-muted/45 px-2.5 py-1.5 text-xs font-bold text-muted-foreground">
                    <Icon
                      icon={
                        openingId === attachment.id
                          ? "material-symbols:progress-activity"
                          : "material-symbols:visibility-rounded"
                      }
                      className={openingId === attachment.id ? "size-4 animate-spin" : "size-4"}
                      aria-hidden="true"
                    />
                    Preview
                  </span>
                </span>
              </button>
              {canReview && attachment.status === "submitted" ? (
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={reviewingAttachmentId === attachment.id}
                    onClick={() => void reviewAttachment(attachment, "rejected")}
                    className="h-8 text-xs"
                  >
                    <Icon icon="material-symbols:close-rounded" className="size-3.5" aria-hidden="true" />
                    Reject
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    disabled={reviewingAttachmentId === attachment.id}
                    onClick={() => void reviewAttachment(attachment, "approved")}
                    className="h-8 bg-brand text-xs text-primary-foreground hover:bg-brand/90"
                  >
                    <Icon
                      icon={
                        reviewingAttachmentId === attachment.id
                          ? "material-symbols:progress-activity"
                          : "material-symbols:check-rounded"
                      }
                      className={
                        reviewingAttachmentId === attachment.id
                          ? "size-3.5 animate-spin"
                          : "size-3.5"
                      }
                      aria-hidden="true"
                    />
                    Approve
                  </Button>
                </div>
              ) : null}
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
    </section>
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
  if (status === "approved") {
    return (
      <span className="mt-2 inline-flex rounded-full bg-brand/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-brand">
        Approved
      </span>
    );
  }

  if (status === "rejected") {
    return (
      <span className="mt-2 inline-flex rounded-full bg-destructive/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-destructive">
        Rejected
      </span>
    );
  }

  return (
    <span className="mt-2 inline-flex rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-amber-700 dark:text-amber-300">
      Awaiting approval
    </span>
  );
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
