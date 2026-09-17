"use client";

/* eslint-disable @next/next/no-img-element -- Local object URLs are used before upload. */
import {
  BadgeCheck,
  ChevronLeft,
  ChevronRight,
  FileText,
  Film,
  Heart,
  Headphones,
  Siren,
  MapPin,
  MessageCircle,
  Paperclip,
  Users,
  type LucideIcon,
} from "lucide-react";
import { useState } from "react";

import type { SelectedIssueAttachment } from "@/components/app/issue-attachment-controls";
import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type IssueRequestPreviewCardProps = {
  attachments: SelectedIssueAttachment[];
  className?: string;
  creatorImageUrl?: string | null;
  creatorName: string;
  description: string;
  issueTypeLabel?: string | null;
  location: string;
  roomIntentLabel?: string | null;
  roomTypeLabel?: string | null;
  scope: string;
  showCreatorName: boolean;
  shortSummary?: string;
  title: string;
  topicLabel: string;
  urgencyLabel?: string | null;
};

export function IssueRequestPreviewCard({
  attachments,
  className,
  creatorImageUrl,
  creatorName,
  description,
  issueTypeLabel,
  location,
  roomIntentLabel,
  roomTypeLabel,
  scope,
  showCreatorName,
  shortSummary,
  title,
  topicLabel,
  urgencyLabel,
}: IssueRequestPreviewCardProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const visibleAttachments = attachments.filter(
    (attachment) => attachment.previewUrl || attachment.file.type,
  );
  const activeAttachment =
    visibleAttachments[Math.min(activeIndex, visibleAttachments.length - 1)] ??
    null;
  const publicName = showCreatorName ? creatorName : "Croxz user";
  const evidenceCount = visibleAttachments.length;

  function showPrevious() {
    setActiveIndex((current) =>
      current === 0 ? visibleAttachments.length - 1 : current - 1,
    );
  }

  function showNext() {
    setActiveIndex((current) => (current + 1) % visibleAttachments.length);
  }

  return (
    <article
      className={cn(
        "rounded-xl bg-background px-4 py-4 ring-1 ring-border/25 dark:ring-white/8",
        className,
      )}
    >
      <div className="flex items-start gap-3">
        <UserAvatar
          imageUrl={showCreatorName ? creatorImageUrl : null}
          name={publicName}
          size="md"
          className="rounded-full"
        />
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="truncate text-sm font-bold">{publicName}</p>
              <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
                Room requester · pending review
              </p>
            </div>
            <span className="inline-flex shrink-0 items-center gap-1.5 rounded-md bg-brand/8 px-2 py-1 text-[11px] font-semibold text-brand">
              <span className="size-1.5 rounded-full bg-brand" aria-hidden="true" />
              Preview
            </span>
          </div>

          <h3 className="mt-4 font-serif text-[1.25rem] font-semibold leading-tight tracking-normal sm:text-[1.45rem]">
            {title.trim() || "Room title will appear here"}
          </h3>

          <p className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
            <MapPin className="size-3.5" aria-hidden="true" />
            {scope} · {location.trim() || "Location not added yet"}
          </p>

          <p className="mt-3 whitespace-pre-line text-sm leading-6 text-muted-foreground">
            {shortSummary?.trim() ||
              "Your short public summary will appear here."}
          </p>

          <div className="mt-3 rounded-lg bg-muted/35 p-3 text-sm leading-6 text-muted-foreground">
            {description.trim() ||
              "Your detailed problem statement will appear here."}
          </div>

          {activeAttachment ? (
            <div className="mt-4 overflow-hidden rounded-xl bg-muted/25">
              <div className="relative">
                <PreviewMedia attachment={activeAttachment} title={title} />
                <div className="pointer-events-none absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-3">
                  <span className="rounded-md bg-background/85 px-2 py-1 text-[10px] font-black uppercase tracking-[0.12em] text-foreground ring-1 ring-border/20 backdrop-blur dark:ring-white/10">
                    {Math.min(activeIndex + 1, visibleAttachments.length)} /{" "}
                    {visibleAttachments.length}
                  </span>
                  <span className="max-w-[70%] truncate rounded-md bg-background/85 px-2 py-1 text-[10px] font-bold text-muted-foreground ring-1 ring-border/20 backdrop-blur dark:ring-white/10">
                    {activeAttachment.file.name}
                  </span>
                </div>
                {visibleAttachments.length > 1 ? (
                  <>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      aria-label="Show previous preview file"
                      className="absolute left-3 top-1/2 size-8 -translate-y-1/2 rounded-full bg-background/85 text-foreground shadow-none ring-1 ring-border/20 backdrop-blur hover:bg-background dark:ring-white/10"
                      onClick={showPrevious}
                    >
                      <ChevronLeft className="size-4" aria-hidden="true" />
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      aria-label="Show next preview file"
                      className="absolute right-3 top-1/2 size-8 -translate-y-1/2 rounded-full bg-background/85 text-foreground shadow-none ring-1 ring-border/20 backdrop-blur hover:bg-background dark:ring-white/10"
                      onClick={showNext}
                    >
                      <ChevronRight className="size-4" aria-hidden="true" />
                    </Button>
                  </>
                ) : null}
              </div>
            </div>
          ) : (
            <div className="mt-4 flex min-h-32 items-center justify-center rounded-xl bg-muted/25 px-4 text-center text-xs font-semibold text-muted-foreground">
              Add evidence files to preview the public media area.
            </div>
          )}

          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
            <PreviewStat icon={Heart} label="0 support" />
            <PreviewStat icon={Users} label="0 affected" />
            <PreviewStat icon={Paperclip} label={`${evidenceCount} evidence`} />
            <PreviewStat icon={MessageCircle} label="0 discussion" />
            {roomTypeLabel ? <PreviewStat icon={FileText} label={roomTypeLabel} /> : null}
            {roomIntentLabel ? <PreviewStat icon={BadgeCheck} label={roomIntentLabel} /> : null}
            <PreviewStat icon={BadgeCheck} label={topicLabel} />
            {issueTypeLabel ? <PreviewStat icon={FileText} label={issueTypeLabel} /> : null}
            {urgencyLabel ? <PreviewStat icon={Siren} label={urgencyLabel} /> : null}
          </div>
        </div>
      </div>
    </article>
  );
}

function PreviewStat({
  icon: Icon,
  label,
}: {
  icon: LucideIcon;
  label: string;
}) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-muted/55 px-2.5 py-1 text-muted-foreground">
      <Icon className="size-3.5" aria-hidden="true" />
      {label}
    </span>
  );
}

function PreviewMedia({
  attachment,
  title,
}: {
  attachment: SelectedIssueAttachment;
  title: string;
}) {
  const { file, previewUrl } = attachment;

  if (file.type.startsWith("image/") && previewUrl) {
    return (
      <img
        src={previewUrl}
        alt={`${title || "Issue"} evidence preview: ${file.name}`}
        className="h-56 w-full object-cover sm:h-60"
      />
    );
  }

  if (file.type.startsWith("video/") && previewUrl) {
    return (
      <video
        src={previewUrl}
        className="h-56 w-full bg-black object-contain sm:h-60"
        controls
        preload="metadata"
      />
    );
  }

  if (file.type.startsWith("audio/") && previewUrl) {
    return (
      <div className="flex h-56 flex-col justify-end bg-muted/40 p-4 sm:h-60">
        <div className="mb-4 flex items-center gap-3 text-muted-foreground">
          <Headphones className="size-5 text-brand" aria-hidden="true" />
          <span className="text-sm font-semibold">{file.name}</span>
        </div>
        <audio src={previewUrl} className="w-full" controls preload="metadata" />
      </div>
    );
  }

  return (
    <div className="flex h-56 flex-col items-center justify-center gap-3 bg-muted/40 px-4 text-center sm:h-60">
      {file.type.startsWith("video/") ? (
        <Film className="size-7 text-brand" aria-hidden="true" />
      ) : (
        <FileText className="size-7 text-brand" aria-hidden="true" />
      )}
      <div>
        <p className="text-sm font-bold">{file.name}</p>
        <p className="mt-1 text-xs font-medium text-muted-foreground">
          {file.type || "Unknown file type"}
        </p>
      </div>
    </div>
  );
}
