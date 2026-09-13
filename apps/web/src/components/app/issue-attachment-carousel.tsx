"use client";

/* eslint-disable @next/next/no-img-element -- Public evidence media uses short-lived signed storage URLs. */
import { ChevronLeft, ChevronRight, FileText, Film, Headphones } from "lucide-react";
import { useMemo, useState } from "react";

import { ImagePreviewDialog } from "@/components/app/image-preview-dialog";
import type { ImagePreview } from "@/components/app/image-preview-dialog";
import { Button } from "@/components/ui/button";
import type { IssueRoom } from "@/lib/crox-data";
import { cn } from "@/lib/utils";

type EvidenceFile = NonNullable<IssueRoom["evidenceFiles"]>[number];

export function IssueAttachmentCarousel({
  files,
  fallbackImage,
  issueSlug,
  title,
  className,
}: {
  files?: EvidenceFile[];
  fallbackImage?: string;
  issueSlug?: string;
  title: string;
  className?: string;
}) {
  const items = useMemo(() => {
    const visibleFiles = (files ?? []).filter((file) => file.url || file.type !== "image");
    if (visibleFiles.length > 0) return visibleFiles;
    if (!fallbackImage) return [];

    return [
      {
        id: "primary-image",
        type: "image" as const,
        fileName: title,
        contentType: "image",
        sizeBytes: 0,
        support: 0,
        url: fallbackImage,
        createdAt: "",
      },
    ];
  }, [fallbackImage, files, title]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [imagePreview, setImagePreview] = useState<ImagePreview | null>(null);
  const activeItem = items[activeIndex] ?? null;
  const hasMultiple = items.length > 1;

  if (!activeItem) return null;

  function showPrevious() {
    setActiveIndex((current) => (current === 0 ? items.length - 1 : current - 1));
  }

  function showNext() {
    setActiveIndex((current) => (current + 1) % items.length);
  }

  return (
    <div className={cn("mt-4 overflow-hidden rounded-xl bg-muted/25", className)}>
      <div className="relative">
        <AttachmentMedia
          file={activeItem}
          issueSlug={issueSlug}
          title={title}
          onImageOpen={setImagePreview}
        />

        <div className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-3">
          <span className="rounded-md bg-background/85 px-2 py-1 text-[10px] font-black uppercase tracking-[0.12em] text-foreground ring-1 ring-border/20 backdrop-blur dark:ring-white/10">
            {activeIndex + 1} / {items.length}
          </span>
          <span className="max-w-[70%] truncate rounded-md bg-background/85 px-2 py-1 text-[10px] font-bold text-muted-foreground ring-1 ring-border/20 backdrop-blur dark:ring-white/10">
            {activeItem.fileName}
          </span>
        </div>

        {hasMultiple ? (
          <>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              aria-label="Show previous attachment"
              className="absolute left-3 top-1/2 size-10 -translate-y-1/2 rounded-full border border-white/35 bg-black/58 p-0 text-white shadow-lg shadow-black/25 ring-1 ring-black/30 backdrop-blur-md hover:bg-black/72 hover:text-white focus-visible:ring-2 focus-visible:ring-brand"
              onClick={showPrevious}
            >
              <ChevronLeft className="size-5 stroke-[2.5]" aria-hidden="true" />
            </Button>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              aria-label="Show next attachment"
              className="absolute right-3 top-1/2 size-10 -translate-y-1/2 rounded-full border border-white/35 bg-black/58 p-0 text-white shadow-lg shadow-black/25 ring-1 ring-black/30 backdrop-blur-md hover:bg-black/72 hover:text-white focus-visible:ring-2 focus-visible:ring-brand"
              onClick={showNext}
            >
              <ChevronRight className="size-5 stroke-[2.5]" aria-hidden="true" />
            </Button>
          </>
        ) : null}
      </div>

      {hasMultiple ? (
        <div className="flex items-center justify-center gap-1.5 px-3 py-2">
          {items.map((item, index) => (
            <button
              key={item.id}
              type="button"
              aria-label={`Show attachment ${index + 1}`}
              onClick={() => setActiveIndex(index)}
              className={cn(
                "h-1.5 rounded-full transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                index === activeIndex
                  ? "w-5 bg-brand"
                  : "w-1.5 bg-muted-foreground/35 hover:bg-muted-foreground/60",
              )}
            />
          ))}
        </div>
      ) : null}

      <ImagePreviewDialog
        preview={imagePreview}
        onClose={() => setImagePreview(null)}
      />
    </div>
  );
}

function AttachmentMedia({
  file,
  issueSlug,
  title,
  onImageOpen,
}: {
  file: EvidenceFile;
  issueSlug?: string;
  title: string;
  onImageOpen: (preview: ImagePreview) => void;
}) {
  if (file.type === "image" && file.url) {
    const isPrimaryImage = file.id === "primary-image";
    return (
      <button
        type="button"
        onClick={() =>
          onImageOpen({
            src: file.url as string,
            alt: isPrimaryImage ? title : `${title} evidence: ${file.fileName}`,
            kind: isPrimaryImage ? "issue" : "evidence",
            title: file.fileName,
            targetId: isPrimaryImage ? issueSlug : file.id,
            supportCount: isPrimaryImage ? undefined : file.support,
            issueSlug,
          })
        }
        className="block w-full cursor-zoom-in text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
        aria-label={`Open ${file.fileName} preview`}
      >
        <img
          src={file.url}
          alt={`${title} evidence: ${file.fileName}`}
          className="h-80 w-full object-cover sm:h-[26rem]"
        />
      </button>
    );
  }

  if (file.type === "video" && file.url) {
    return (
      <video
        src={file.url}
        className="h-80 w-full bg-black object-contain sm:h-[26rem]"
        controls
        preload="metadata"
      />
    );
  }

  if (file.type === "audio" && file.url) {
    return (
      <div className="flex h-80 flex-col justify-end bg-muted/40 p-4 sm:h-[26rem]">
        <div className="mb-4 flex items-center gap-3 text-muted-foreground">
          <Headphones className="size-5 text-brand" aria-hidden="true" />
          <span className="text-sm font-semibold">{file.fileName}</span>
        </div>
        <audio src={file.url} className="w-full" controls preload="metadata" />
      </div>
    );
  }

  return (
    <div className="flex h-80 flex-col items-center justify-center gap-3 bg-muted/40 px-4 text-center sm:h-[26rem]">
      {file.type === "video" ? (
        <Film className="size-7 text-brand" aria-hidden="true" />
      ) : (
        <FileText className="size-7 text-brand" aria-hidden="true" />
      )}
      <div>
        <p className="text-sm font-bold">{file.fileName}</p>
        <p className="mt-1 text-xs font-medium text-muted-foreground">
          {file.contentType}
        </p>
      </div>
    </div>
  );
}
