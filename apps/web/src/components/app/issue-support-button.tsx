"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import { Heart, ThumbsUp } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  setIssueCommentSupport,
  setIssueEvidenceSupport,
} from "@/lib/crox-issues";
import { cn } from "@/lib/utils";

type SupportKind = "comment" | "evidence";

export function IssueSupportButton({
  kind,
  targetId,
  initialCount,
  className,
  icon = "heart",
}: {
  kind: SupportKind;
  targetId: string;
  initialCount: number;
  className?: string;
  icon?: "heart" | "thumb";
}) {
  const { getToken, isSignedIn } = useAuth();
  const [isSupporting, setIsSupporting] = useState(false);
  const [supportCount, setSupportCount] = useState(initialCount);
  const [isSaving, setIsSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const label = isSupporting ? "Remove support" : "Support";

  async function toggleSupport() {
    if (!isSignedIn) {
      setErrorMessage(`Sign in to support this ${kind}.`);
      return;
    }

    setIsSaving(true);
    setErrorMessage(null);
    try {
      const next = !isSupporting;
      const response =
        kind === "comment"
          ? await setIssueCommentSupport(targetId, next, getToken)
          : await setIssueEvidenceSupport(targetId, next, getToken);
      setIsSupporting(next);
      setSupportCount(response.support_count);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Support could not be updated.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  const buttonClassName = cn(
    "h-8 gap-1.5 px-2.5 text-xs",
    isSupporting && "border-brand/50 bg-brand/10 text-brand hover:bg-brand/15",
    className,
  );
  const Icon = icon === "thumb" ? ThumbsUp : Heart;

  if (!isSignedIn) {
    return (
      <SignInButton mode="redirect">
        <Button
          type="button"
          variant="secondary"
          className={buttonClassName}
          aria-label={`Sign in to support this ${kind}`}
          title={`Sign in to support this ${kind}`}
        >
          <Icon className="size-3.5" aria-hidden="true" />
          <span>{formatCount(supportCount)}</span>
        </Button>
      </SignInButton>
    );
  }

  return (
    <span className="inline-flex items-center gap-2">
      <Button
        type="button"
        variant="secondary"
        className={buttonClassName}
        disabled={isSaving}
        aria-pressed={isSupporting}
        aria-label={`${label} this ${kind}`}
        title={`${label} this ${kind}`}
        onClick={() => void toggleSupport()}
      >
        <Icon
          className={cn("size-3.5", isSupporting && "fill-current")}
          aria-hidden="true"
        />
        <span>{formatCount(supportCount)}</span>
      </Button>
      {errorMessage ? (
        <span className="max-w-40 text-[11px] font-semibold text-destructive">
          {errorMessage}
        </span>
      ) : null}
    </span>
  );
}

function formatCount(value: number) {
  if (value < 1000) return String(value);
  if (value < 100000) return `${(value / 1000).toFixed(1)}K`;
  return `${Math.round(value / 1000)}K`;
}
