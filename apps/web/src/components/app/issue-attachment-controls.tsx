"use client";

import { Icon } from "@iconify/react";
import { useId, useRef } from "react";

import { cn } from "@/lib/utils";

const MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024;
const ACCEPTED_ATTACHMENT_TYPES = [
  "image/*",
  "video/*",
  "audio/*",
  "application/pdf",
  "text/plain",
  "text/csv",
  ".doc",
  ".docx",
  ".xls",
  ".xlsx",
].join(",");

export type SelectedIssueAttachment = {
  id: string;
  file: File;
  previewUrl?: string;
  uploadError?: string;
  uploadPercent?: number;
  uploadStatus?: "queued" | "uploading" | "saving" | "uploaded" | "failed";
};

export function IssueAttachmentControls({
  compact = false,
  disabled = false,
  files,
  onFilesChange,
}: {
  compact?: boolean;
  disabled?: boolean;
  files: SelectedIssueAttachment[];
  onFilesChange: (files: SelectedIssueAttachment[]) => void;
}) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement | null>(null);

  function addFiles(nextFiles: FileList | null) {
    if (!nextFiles) return;
    const accepted = Array.from(nextFiles)
      .filter((file) => file.size > 0 && file.size <= MAX_FILE_SIZE_BYTES)
      .map((file) => ({
        id: `${file.name}-${file.size}-${file.lastModified}-${crypto.randomUUID()}`,
        file,
        previewUrl: URL.createObjectURL(file),
      }));

    if (accepted.length === 0) return;
    onFilesChange([...files, ...accepted]);
    if (inputRef.current) inputRef.current.value = "";
  }

  function removeFile(fileId: string) {
    const removedFile = files.find((file) => file.id === fileId);
    if (removedFile?.previewUrl) URL.revokeObjectURL(removedFile.previewUrl);
    onFilesChange(files.filter((file) => file.id !== fileId));
  }

  return (
    <div className={cn("space-y-2", compact ? "mt-3" : "mt-4")}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
          Proof files
        </p>
        {files.length > 0 ? (
          <label
            htmlFor={inputId}
            className={cn(
              "inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-background px-2.5 py-1.5 text-xs font-bold text-brand ring-1 ring-border/30 transition hover:bg-muted/35",
              disabled && "pointer-events-none opacity-60",
            )}
          >
            <Icon icon="material-symbols:upload-file-rounded" className="size-4" aria-hidden="true" />
            Add more
          </label>
        ) : null}
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          multiple
          accept={ACCEPTED_ATTACHMENT_TYPES}
          disabled={disabled}
          className="sr-only"
          onChange={(event) => addFiles(event.target.files)}
        />
      </div>

      <div className={cn("grid gap-2", compact ? "grid-cols-1" : "sm:grid-cols-2")}>
        {files.length === 0 ? (
          <label
            htmlFor={inputId}
            className={cn(
              "flex min-h-24 cursor-pointer items-start gap-3 rounded-lg border border-dashed border-border/45 bg-background/58 px-3 py-3 text-xs text-muted-foreground transition hover:border-brand/45 hover:bg-brand/5 dark:border-white/12",
              disabled && "pointer-events-none opacity-60",
            )}
          >
            <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
              <Icon icon="material-symbols:attach-file-add-rounded" className="size-4" aria-hidden="true" />
            </span>
            <span className="grid gap-1">
              <span className="font-bold text-foreground">Upload evidence</span>
              <span className="font-medium leading-5">
                Add at least 2 issue photos. Short videos, audio, PDFs, spreadsheets, and documents are allowed as extra evidence. 100 MB max each.
              </span>
            </span>
          </label>
        ) : null}

        {files.map(({ id, file, uploadError, uploadPercent, uploadStatus }) => (
          <div
            key={id}
            className="grid min-w-0 gap-2 rounded-lg bg-background/58 px-3 py-2 ring-1 ring-border/20 dark:ring-white/8"
          >
            <div className="flex min-w-0 items-center justify-between gap-2">
              <span className="flex min-w-0 items-center gap-2">
                <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                  <Icon icon={iconForFile(file)} className="size-4" aria-hidden="true" />
                </span>
                <span className="min-w-0">
                  <span className="block truncate text-xs font-bold">{file.name}</span>
                  <span className="block truncate text-[10px] font-semibold text-muted-foreground">
                    {file.type || "Unknown type"} · {formatBytes(file.size)}
                  </span>
                </span>
              </span>
              <span className="flex shrink-0 items-center gap-1.5">
                {uploadStatus ? (
                  <span
                    className={cn(
                      "rounded-full px-2 py-1 text-[10px] font-black uppercase tracking-[0.1em]",
                      uploadStatus === "failed"
                        ? "bg-destructive/10 text-destructive"
                        : uploadStatus === "uploaded"
                          ? "bg-brand/10 text-brand"
                          : "bg-muted text-muted-foreground",
                    )}
                  >
                    {uploadStatusLabel(uploadStatus)}
                  </span>
                ) : null}
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => removeFile(id)}
                  className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:cursor-not-allowed disabled:opacity-60"
                  aria-label={`Remove ${file.name}`}
                >
                  <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
                </button>
              </span>
            </div>
            {uploadStatus && uploadStatus !== "queued" ? (
              <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                <div
                  className={cn(
                    "h-full rounded-full transition-all",
                    uploadStatus === "failed" ? "bg-destructive" : "bg-brand",
                  )}
                  style={{ width: `${uploadStatus === "failed" ? 100 : uploadPercent ?? 0}%` }}
                />
              </div>
            ) : null}
            {uploadError ? (
              <p className="text-[11px] font-semibold text-destructive">{uploadError}</p>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}

function uploadStatusLabel(status: NonNullable<SelectedIssueAttachment["uploadStatus"]>) {
  if (status === "queued") return "Queued";
  if (status === "uploading") return "Uploading";
  if (status === "saving") return "Saving";
  if (status === "uploaded") return "Uploaded";
  return "Failed";
}

function iconForFile(file: File) {
  if (file.type.startsWith("image/")) return "material-symbols:add-photo-alternate-rounded";
  if (file.type.startsWith("video/")) return "material-symbols:video-file-rounded";
  if (file.type.startsWith("audio/")) return "material-symbols:mic-rounded";
  if (file.type === "application/pdf") return "material-symbols:picture-as-pdf-rounded";
  return "material-symbols:description-rounded";
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
