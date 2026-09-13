/* eslint-disable @next/next/no-img-element -- Public issue images can come from external storage URLs. */
"use client";

import { Check, Download, ExternalLink, Share2, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import { ContentReportButton } from "@/components/app/content-report-button";
import { IssueSupportButton } from "@/components/app/issue-support-button";
import { cn } from "@/lib/utils";

export type ImagePreview = {
  src: string;
  alt: string;
  kind?: "issue" | "evidence" | "feed" | "image" | "news";
  title?: string;
  targetId?: string;
  supportCount?: number;
  issueSlug?: string;
  description?: string;
};

export function PreviewableImage({
  preview,
  className,
  imageClassName,
  children,
}: {
  preview: ImagePreview;
  className?: string;
  imageClassName?: string;
  children?: ReactNode;
}) {
  const [activePreview, setActivePreview] = useState<ImagePreview | null>(null);

  return (
    <>
      <button
        type="button"
        onClick={() => setActivePreview(preview)}
        className={cn(
          "block w-full cursor-zoom-in overflow-hidden text-left transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
          className,
        )}
        aria-label={`Open ${preview.title ?? preview.alt} preview`}
      >
        {children ?? (
          <img src={preview.src} alt={preview.alt} className={imageClassName} />
        )}
      </button>

      <ImagePreviewDialog
        preview={activePreview}
        onClose={() => setActivePreview(null)}
      />
    </>
  );
}

export function ImagePreviewDialog({
  preview,
  onClose,
}: {
  preview: ImagePreview | null;
  onClose: () => void;
}) {
  const [sharedSrc, setSharedSrc] = useState<string | null>(null);

  useEffect(() => {
    if (!preview) return;

    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [onClose, preview]);

  if (!preview) return null;

  const isShared = sharedSrc === preview.src;

  async function sharePreview() {
    if (!preview) return;

    try {
      if (navigator.share) {
        await navigator.share({
          title: preview.title ?? "Croxz issue image",
          url: preview.src,
        });
        return;
      }

      if (navigator.clipboard) {
        await navigator.clipboard.writeText(preview.src);
        setSharedSrc(preview.src);
        window.setTimeout(() => setSharedSrc(null), 1800);
      }
    } catch {
      setSharedSrc(null);
    }
  }

  const description =
    preview.description ??
    (preview.kind === "evidence"
      ? "Evidence image attached to this issue room."
      : preview.kind === "issue"
        ? "Primary issue room image."
        : "Image attached to this Croxz feed item.");

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={preview.title ?? "Image preview"}
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/88 p-4 backdrop-blur-xl"
      onClick={onClose}
    >
      <div
        className="relative max-h-[92vh] w-full max-w-5xl overflow-hidden rounded-xl bg-card ring-1 ring-border/35 dark:ring-white/10"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
          <p className="min-w-0 truncate text-sm font-bold">
            {preview.title ?? "Image preview"}
          </p>
          <div className="flex shrink-0 items-center gap-2">
            {preview.kind === "issue" && preview.targetId ? (
              <ContentReportButton compact targetId={preview.targetId} targetType="issue" />
            ) : null}
            <button
              type="button"
              onClick={() => void sharePreview()}
              className="flex h-9 items-center gap-1.5 rounded-lg bg-muted/35 px-2.5 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              aria-label={isShared ? "Image link copied" : "Share image"}
              title={isShared ? "Copied" : "Share image"}
            >
              {isShared ? (
                <Check className="size-4 text-brand" aria-hidden="true" />
              ) : (
                <Share2 className="size-4" aria-hidden="true" />
              )}
              <span className="hidden sm:inline">{isShared ? "Copied" : "Share"}</span>
            </button>
            <a
              href={preview.src}
              target="_blank"
              rel="noreferrer"
              className="flex h-9 items-center gap-1.5 rounded-lg bg-muted/35 px-2.5 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              aria-label="Open image in a new tab"
              title="Open image"
            >
              <ExternalLink className="size-4" aria-hidden="true" />
              <span className="hidden sm:inline">Open</span>
            </a>
            <a
              href={preview.src}
              download
              className="flex h-9 items-center gap-1.5 rounded-lg bg-muted/35 px-2.5 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              aria-label="Download image"
              title="Download image"
            >
              <Download className="size-4" aria-hidden="true" />
              <span className="hidden sm:inline">Save</span>
            </a>
            <button
              type="button"
              onClick={onClose}
              className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted/35 text-muted-foreground transition hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              aria-label="Close image preview"
            >
              <X className="size-4" aria-hidden="true" />
            </button>
          </div>
        </div>
        <div className="max-h-[calc(92vh-3.75rem)] overflow-auto bg-black">
          <img
            src={preview.src}
            alt={preview.alt}
            className="mx-auto max-h-[calc(92vh-3.75rem)] w-auto max-w-full object-contain"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 dark:border-white/8">
          <p className="text-xs font-semibold text-muted-foreground">{description}</p>
          <div className="flex flex-wrap items-center gap-2">
            {preview.kind === "evidence" && preview.targetId ? (
              <IssueSupportButton
                kind="evidence"
                targetId={preview.targetId}
                initialCount={preview.supportCount ?? 0}
              />
            ) : null}
            {preview.issueSlug ? (
              <Link
                href={`/issues/${preview.issueSlug}`}
                className="inline-flex h-8 items-center rounded-lg bg-muted/35 px-2.5 text-xs font-bold text-muted-foreground transition hover:bg-muted hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
              >
                View room
              </Link>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
