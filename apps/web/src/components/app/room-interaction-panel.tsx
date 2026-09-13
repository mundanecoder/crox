"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import { Bell, BellOff, FileText, MessageCircle, Users } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  getIssueEngagement,
  setIssueAffected,
  setIssueWatching,
  type Issue,
  type IssueEngagement,
} from "@/lib/crox-issues";

export function RoomInteractionPanel({
  issue,
  onSelectTab,
}: {
  issue: Issue;
  onSelectTab?: (tab: "evidence" | "discussion") => void;
}) {
  const { getToken, isLoaded, isSignedIn } = useAuth();
  const [engagement, setEngagement] = useState<IssueEngagement>({
    watcher_count: issue.watcher_count,
    affected_count: issue.affected_count,
    is_watching: false,
    is_affected: false,
  });
  const [pendingAction, setPendingAction] = useState<"watch" | "affected" | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;

    async function loadEngagement() {
      if (!isLoaded || !isSignedIn) return;
      try {
        const nextEngagement = await getIssueEngagement(issue.slug, getToken);
        if (isCurrent) setEngagement(nextEngagement);
      } catch {
        if (isCurrent) setErrorMessage("Room status could not be refreshed.");
      }
    }

    void loadEngagement();
    return () => {
      isCurrent = false;
    };
  }, [getToken, isLoaded, isSignedIn, issue.slug]);

  async function toggleWatch() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to watch this room.");
      return;
    }

    setPendingAction("watch");
    setErrorMessage(null);
    try {
      const nextIssue = await setIssueWatching(
        issue.slug,
        !engagement.is_watching,
        getToken,
      );
      setEngagement((current) => ({
        ...current,
        watcher_count: nextIssue.watcher_count,
        is_watching: !current.is_watching,
      }));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Room watch status could not be updated.",
      );
    } finally {
      setPendingAction(null);
    }
  }

  async function toggleAffected() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to mark yourself affected.");
      return;
    }

    setPendingAction("affected");
    setErrorMessage(null);
    try {
      const nextIssue = await setIssueAffected(
        issue.slug,
        !engagement.is_affected,
        getToken,
      );
      setEngagement((current) => ({
        ...current,
        affected_count: nextIssue.affected_count,
        is_affected: !current.is_affected,
      }));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Affected status could not be updated.",
      );
    } finally {
      setPendingAction(null);
    }
  }

  return (
    <section className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
      <div className="grid gap-3 sm:grid-cols-2">
        <StatPill
          icon={Bell}
          label="Watching"
          value={formatCount(engagement.watcher_count)}
        />
        <StatPill
          icon={Users}
          label="Affected"
          value={formatCount(engagement.affected_count)}
        />
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {isSignedIn ? (
          <>
            <Button
              type="button"
              className="size-10 bg-brand p-0 text-primary-foreground hover:bg-brand/90"
              disabled={pendingAction === "watch"}
              aria-label={engagement.is_watching ? "Stop watching room" : "Watch room"}
              title={engagement.is_watching ? "Stop watching room" : "Watch room"}
              onClick={() => void toggleWatch()}
            >
              {engagement.is_watching ? (
                <BellOff className="size-4" aria-hidden="true" />
              ) : (
                <Bell className="size-4" aria-hidden="true" />
              )}
              <span className="sr-only">
                {engagement.is_watching ? "Stop watching room" : "Watch room"}
              </span>
            </Button>
            <Button
              type="button"
              variant={engagement.is_affected ? "default" : "secondary"}
              className="size-10 p-0"
              disabled={pendingAction === "affected"}
              aria-label={
                engagement.is_affected ? "Remove affected marker" : "Mark yourself affected"
              }
              title={
                engagement.is_affected ? "Remove affected marker" : "Mark yourself affected"
              }
              onClick={() => void toggleAffected()}
            >
              <Users className="size-4" aria-hidden="true" />
              <span className="sr-only">
                {engagement.is_affected ? "Remove affected marker" : "Mark yourself affected"}
              </span>
            </Button>
          </>
        ) : (
          <>
            <SignInButton mode="redirect" forceRedirectUrl={`/issues/${issue.slug}`}>
              <Button
                className="size-10 bg-brand p-0 text-primary-foreground hover:bg-brand/90"
                aria-label="Sign in to watch room"
                title="Sign in to watch room"
              >
                <Bell className="size-4" aria-hidden="true" />
                <span className="sr-only">Sign in to watch room</span>
              </Button>
            </SignInButton>
            <SignInButton mode="redirect" forceRedirectUrl={`/issues/${issue.slug}`}>
              <Button
                variant="secondary"
                className="size-10 p-0"
                aria-label="Sign in to mark yourself affected"
                title="Sign in to mark yourself affected"
              >
                <Users className="size-4" aria-hidden="true" />
                <span className="sr-only">Sign in to mark yourself affected</span>
              </Button>
            </SignInButton>
          </>
        )}
        <Button
          type="button"
          variant="secondary"
          className="size-10 p-0"
          asChild={!onSelectTab}
          onClick={onSelectTab ? () => onSelectTab("evidence") : undefined}
        >
          {onSelectTab ? (
            <>
              <FileText className="size-4" aria-hidden="true" />
              <span className="sr-only">Add evidence</span>
            </>
          ) : (
            <a href="#evidence" aria-label="Add evidence" title="Add evidence">
              <FileText className="size-4" aria-hidden="true" />
              <span className="sr-only">Add evidence</span>
            </a>
          )}
        </Button>
        <Button
          type="button"
          variant="secondary"
          className="size-10 p-0"
          asChild={!onSelectTab}
          onClick={onSelectTab ? () => onSelectTab("discussion") : undefined}
        >
          {onSelectTab ? (
            <>
              <MessageCircle className="size-4" aria-hidden="true" />
              <span className="sr-only">Join discussion</span>
            </>
          ) : (
            <a href="#discussion" aria-label="Join discussion" title="Join discussion">
              <MessageCircle className="size-4" aria-hidden="true" />
              <span className="sr-only">Join discussion</span>
            </a>
          )}
        </Button>
      </div>

      {errorMessage ? (
        <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
          {errorMessage}
        </p>
      ) : null}
    </section>
  );
}

function StatPill({
  icon: Icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-3 rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
        <Icon className="size-4" aria-hidden="true" />
      </span>
      <span>
        <span className="block text-lg font-black">{value}</span>
        <span className="block text-xs font-semibold text-muted-foreground">{label}</span>
      </span>
    </div>
  );
}

function formatCount(value: number) {
  if (value < 1000) return String(value);
  if (value < 100000) return `${(value / 1000).toFixed(1)}K`;
  return `${Math.round(value / 1000)}K`;
}
