"use client";

import { Icon } from "@iconify/react";
import { useEffect } from "react";

import {
  IssueRequestPreviewCard,
  type IssueRequestPreviewCardProps,
} from "@/components/app/issue-request-preview-card";
import { Button } from "@/components/ui/button";

export function IssueRequestPreviewDialog({
  isOpen,
  onClose,
  preview,
}: {
  isOpen: boolean;
  onClose: () => void;
  preview: IssueRequestPreviewCardProps;
}) {
  useEffect(() => {
    if (!isOpen) return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-[1200] flex items-center justify-center bg-background/82 p-3 backdrop-blur-xl sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-labelledby="issue-preview-dialog-title"
    >
      <button
        type="button"
        className="absolute inset-0 cursor-default"
        aria-label="Close public preview"
        onClick={onClose}
      />
      <div className="relative flex max-h-[92vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
        <div className="flex items-start justify-between gap-4 border-b border-border/30 px-4 py-3 sm:px-5">
          <div>
            <p
              id="issue-preview-dialog-title"
              className="text-sm font-bold text-foreground"
            >
              Public preview
            </p>
            <p className="mt-1 text-xs font-medium text-muted-foreground">
              Shown only after moderator approval.
            </p>
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className="size-9 shrink-0 px-0"
            aria-label="Close public preview"
            onClick={onClose}
          >
            <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
          </Button>
        </div>
        <div className="overflow-y-auto p-3 sm:p-5">
          <IssueRequestPreviewCard {...preview} />
        </div>
      </div>
    </div>
  );
}
