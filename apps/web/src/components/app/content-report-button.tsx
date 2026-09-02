"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  reportIssue,
  reportIssueComment,
  type IssueReportReason,
} from "@/lib/crox-issues";
import { cn } from "@/lib/utils";

const reportReasons: Array<{
  value: IssueReportReason;
  label: string;
}> = [
  { value: "false_or_misleading", label: "False or misleading" },
  { value: "wrong_issue", label: "Wrong issue" },
  { value: "sensitive_or_private", label: "Private or sensitive" },
  { value: "harassment_or_abuse", label: "Harassment or abuse" },
  { value: "spam", label: "Spam" },
  { value: "other", label: "Other" },
];

export function ContentReportButton({
  compact = false,
  targetId,
  targetType,
}: {
  compact?: boolean;
  targetId: string;
  targetType: "issue" | "comment";
}) {
  const { getToken, isSignedIn } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [reason, setReason] = useState<IssueReportReason>("false_or_misleading");
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const targetLabel = targetType === "issue" ? "issue room" : "comment";

  async function submitReport() {
    setErrorMessage(null);
    setStatusMessage(null);

    if (!isSignedIn) {
      setErrorMessage(`Sign in to report this ${targetLabel}.`);
      return;
    }

    setIsSubmitting(true);
    try {
      const payload = { reason, message: message.trim() };
      if (targetType === "issue") {
        await reportIssue(targetId, payload, getToken);
      } else {
        await reportIssueComment(targetId, payload, getToken);
      }
      setStatusMessage("Report sent to moderators.");
      setIsOpen(false);
      setMessage("");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Report could not be submitted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <>
      <Button
        type="button"
        size="sm"
        variant="secondary"
        className={cn(
          compact
            ? "h-8 rounded-full border-transparent bg-muted/50 px-2.5 text-[11px] font-black text-destructive shadow-none hover:bg-destructive/10 hover:text-destructive"
            : "h-9 rounded-lg text-destructive hover:text-destructive",
        )}
        onClick={() => setIsOpen((current) => !current)}
        aria-label={`Report ${targetLabel}`}
      >
        <Icon icon="material-symbols:flag-rounded" className="size-3.5" aria-hidden="true" />
        {compact ? <span className="sr-only">Report</span> : "Report"}
      </Button>

      {isOpen ? (
        <div className="fixed inset-0 z-[1300] flex items-center justify-center bg-background/35 p-4 backdrop-blur-sm">
          <div className="w-full max-w-sm rounded-xl border border-border/35 bg-background/92 p-4 shadow-xl shadow-black/25 backdrop-blur-xl dark:border-white/10">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-black uppercase tracking-[0.12em] text-muted-foreground">
                  Report {targetLabel}
                </p>
                <h3 className="mt-1 text-sm font-bold">
                  Send this to moderators
                </h3>
              </div>
              <button
                type="button"
                className="flex size-8 cursor-pointer items-center justify-center rounded-lg text-muted-foreground transition hover:bg-muted/50 hover:text-foreground"
                onClick={() => setIsOpen(false)}
                disabled={isSubmitting}
                aria-label="Close report dialog"
              >
                <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
              </button>
            </div>
            <select
              value={reason}
              onChange={(event) => setReason(event.target.value as IssueReportReason)}
              className="mt-3 h-10 w-full cursor-pointer rounded-lg bg-muted/30 px-3 text-sm font-bold outline-none ring-1 ring-border/25 focus:ring-brand"
              disabled={isSubmitting}
            >
              {reportReasons.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Add context for moderators."
              className="mt-3 min-h-24 w-full resize-y rounded-lg bg-muted/30 px-3 py-2 text-sm font-medium leading-6 outline-none ring-1 ring-border/25 placeholder:text-muted-foreground/70 focus:ring-brand"
              disabled={isSubmitting}
            />
            <div className="mt-3 flex justify-end gap-2">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="h-9 rounded-lg"
                onClick={() => setIsOpen(false)}
                disabled={isSubmitting}
              >
                Cancel
              </Button>
              <Button
                type="button"
                size="sm"
                className="h-9 rounded-lg bg-destructive px-3 text-destructive-foreground hover:bg-destructive/90"
                disabled={isSubmitting}
                onClick={() => void submitReport()}
              >
                {isSubmitting ? (
                  <Icon
                    icon="material-symbols:progress-activity"
                    className="size-4 animate-spin"
                    aria-hidden="true"
                  />
                ) : null}
                Send report
              </Button>
            </div>
            {errorMessage ? (
              <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
                {errorMessage}
              </p>
            ) : null}
            {statusMessage ? (
              <p className="mt-3 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
                {statusMessage}
              </p>
            ) : null}
          </div>
        </div>
      ) : null}
    </>
  );
}
