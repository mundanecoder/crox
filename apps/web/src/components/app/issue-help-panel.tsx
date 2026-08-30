"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import { CheckCircle2, HandHeart } from "lucide-react";
import { useState } from "react";

import type { IssueRoom } from "@/lib/crox-data";
import { issueHelpLabel } from "@/lib/issue-help";
import { cn } from "@/lib/utils";

type IssueHelpPanelProps = {
  slug: string;
  helpTypes: string[];
  assignments: IssueRoom["helpAssignments"];
  compact?: boolean;
};

export function IssueHelpPanel({
  slug,
  helpTypes,
  assignments,
  compact = false,
}: IssueHelpPanelProps) {
  const { isSignedIn } = useAuth();
  const [raisedHelpType, setRaisedHelpType] = useState<string | null>(null);

  if (!helpTypes.length) return null;

  const assignedByType = new Map<string, IssueRoom["helpAssignments"]>();
  for (const assignment of assignments) {
    const existing = assignedByType.get(assignment.helpType) ?? [];
    existing.push(assignment);
    assignedByType.set(assignment.helpType, existing);
  }

  return (
    <div className={cn("space-y-2", compact ? "mt-4" : "")}>
      <div className="flex items-center gap-2 text-[11px] font-black uppercase tracking-[0.14em] text-muted-foreground">
        <HandHeart className="size-3.5 text-brand" aria-hidden="true" />
        Help needed
      </div>
      <div className="flex flex-wrap gap-2">
        {helpTypes.map((helpType) => {
          const assigned = assignedByType.get(helpType) ?? [];
          const hasAssigned = assigned.length > 0;
          return (
            <div
              key={helpType}
              className="rounded-xl bg-muted/20 px-3 py-2 ring-1 ring-border/20 dark:ring-white/8"
            >
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-foreground">
                  {issueHelpLabel(helpType)}
                </span>
                {hasAssigned ? (
                  <span className="inline-flex items-center gap-1 text-[11px] font-bold text-brand">
                    <CheckCircle2 className="size-3" aria-hidden="true" />
                    Assigned
                  </span>
                ) : isSignedIn ? (
                  <button
                    type="button"
                    className="text-[11px] font-black text-brand transition hover:text-brand/80"
                    onClick={() => setRaisedHelpType(helpType)}
                  >
                    Raise hand
                  </button>
                ) : (
                  <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
                    <button
                      type="button"
                      className="text-[11px] font-black text-brand transition hover:text-brand/80"
                    >
                      Raise hand
                    </button>
                  </SignInButton>
                )}
              </div>
              {hasAssigned ? (
                <p className="mt-1 text-[11px] font-semibold text-muted-foreground">
                  {assigned.map((item) => item.displayName).join(", ")}
                </p>
              ) : null}
              {raisedHelpType === helpType ? (
                <p className="mt-1 text-[11px] font-semibold text-brand">
                  Interest noted. Full verification comes later.
                </p>
              ) : null}
            </div>
          );
        })}
      </div>

      {raisedHelpType ? (
        <p className="rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand ring-1 ring-brand/20">
          You raised your hand for {issueHelpLabel(raisedHelpType).toLowerCase()}.
          The full application and proof flow will be added later.
        </p>
      ) : null}
    </div>
  );
}
