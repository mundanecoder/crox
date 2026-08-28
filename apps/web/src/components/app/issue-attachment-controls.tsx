"use client";

import { Icon } from "@iconify/react";

import { cn } from "@/lib/utils";

const attachmentTypes = [
  {
    label: "Photo",
    description: "Image upload",
    icon: "material-symbols:add-photo-alternate-rounded",
  },
  {
    label: "Video",
    description: "Clip upload",
    icon: "material-symbols:video-file-rounded",
  },
  {
    label: "Document",
    description: "PDF or notice",
    icon: "material-symbols:description-rounded",
  },
  {
    label: "Audio",
    description: "Voice note",
    icon: "material-symbols:mic-rounded",
  },
  {
    label: "Link",
    description: "Source URL",
    icon: "material-symbols:link-rounded",
  },
];

export function IssueAttachmentControls({
  compact = false,
}: {
  compact?: boolean;
}) {
  return (
    <div className={cn("space-y-2", compact ? "mt-3" : "mt-4")}>
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
          Attachments
        </p>
      </div>
      <div className={cn("grid gap-2", compact ? "grid-cols-2 sm:grid-cols-5" : "sm:grid-cols-5")}>
        {attachmentTypes.map((attachment) => (
          <button
            key={attachment.label}
            type="button"
            disabled
            title={`${attachment.label} upload is not available yet`}
            className="flex min-w-0 items-center gap-2 rounded-xl bg-background/58 px-3 py-2 text-left opacity-55 ring-1 ring-border/20 dark:ring-white/8"
          >
            <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground">
              <Icon icon={attachment.icon} className="size-4" aria-hidden="true" />
            </span>
            <span className="min-w-0">
              <span className="block truncate text-xs font-bold">{attachment.label}</span>
              <span className="block truncate text-[10px] font-semibold text-muted-foreground">
                {attachment.description}
              </span>
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
