"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import {
  createIssueSignal,
  getIssueSignals,
  type IssueSignalSummary,
  type IssueSignalType,
} from "@/lib/crox-issues";
import { cn } from "@/lib/utils";

const signalOptions = [
  {
    type: "accurate",
    label: "Looks accurate",
    icon: "material-symbols:verified-rounded",
  },
  {
    type: "saw_locally",
    label: "Saw locally",
    icon: "material-symbols:location-on-rounded",
  },
  {
    type: "wrong_location",
    label: "Wrong location",
    icon: "material-symbols:wrong-location-rounded",
  },
  {
    type: "needs_more_evidence",
    label: "Needs evidence",
    icon: "material-symbols:fact-check-rounded",
  },
  {
    type: "might_be_false",
    label: "Might be false",
    icon: "material-symbols:report-rounded",
  },
  {
    type: "duplicate",
    label: "Duplicate",
    icon: "material-symbols:content-copy-rounded",
  },
  {
    type: "sensitive_or_private",
    label: "Sensitive info",
    icon: "material-symbols:privacy-tip-rounded",
  },
] satisfies Array<{ type: IssueSignalType; label: string; icon: string }>;

export function IssueSignalsPanel({
  slug,
  windowEndsAt,
}: {
  slug: string;
  windowEndsAt: string | null;
}) {
  const { getToken, isLoaded, isSignedIn } = useAuth();
  const [summary, setSummary] = useState<IssueSignalSummary | null>(null);
  const [selectedSignal, setSelectedSignal] = useState<IssueSignalType>("accurate");
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;
    if (!isLoaded || !isSignedIn) return;

    async function loadSignals() {
      setIsLoading(true);
      setErrorMessage(null);
      try {
        const nextSummary = await getIssueSignals(slug, getToken);
        if (!isCurrent) return;
        setSummary(nextSummary);
        setSelectedSignal(nextSummary.my_signal?.signal_type ?? "accurate");
        setMessage(nextSummary.my_signal?.message ?? "");
      } catch (error) {
        if (!isCurrent) return;
        setErrorMessage(
          error instanceof Error
            ? error.message
            : "Community signals could not be loaded.",
        );
      } finally {
        if (isCurrent) setIsLoading(false);
      }
    }

    void loadSignals();
    return () => {
      isCurrent = false;
    };
  }, [getToken, isLoaded, isSignedIn, slug]);

  const fallbackWindowOpen = useMemo(() => {
    if (!windowEndsAt) return true;
    return new Date(windowEndsAt) > new Date();
  }, [windowEndsAt]);
  const isWindowOpen = summary?.is_window_open ?? fallbackWindowOpen;
  const activeWindowEndsAt = summary?.window_ends_at ?? windowEndsAt;

  async function submitSignal() {
    if (!isSignedIn || isSaving || !isWindowOpen) return;
    setIsSaving(true);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      await createIssueSignal(
        slug,
        {
          signal_type: selectedSignal,
          message: message.trim() || null,
        },
        getToken,
      );
      const nextSummary = await getIssueSignals(slug, getToken);
      setSummary(nextSummary);
      setStatusMessage("Signal saved.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Community signal could not be saved.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <section id="signals" className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
            Signals
          </p>
          <h2 className="mt-1 text-base font-bold">
            Community context for the first 24 hours.
          </h2>
        </div>
        <span className="rounded-full bg-muted/45 px-2.5 py-1 text-xs font-bold text-muted-foreground">
          {isWindowOpen ? signalWindowLabel(activeWindowEndsAt) : "Signal window ended"}
        </span>
      </div>

      <div className="grid gap-3 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <div className="grid gap-2 sm:grid-cols-2">
            {signalOptions.map((option) => (
              <button
                key={option.type}
                type="button"
                disabled={!isSignedIn || !isWindowOpen}
                onClick={() => setSelectedSignal(option.type)}
                className={cn(
                  "flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-left text-xs font-bold ring-1 transition disabled:cursor-not-allowed disabled:opacity-55",
                  selectedSignal === option.type
                    ? "bg-brand text-primary-foreground ring-brand"
                    : "bg-background/70 text-muted-foreground ring-border/20 hover:text-foreground",
                )}
              >
                <Icon icon={option.icon} className="size-4 shrink-0" aria-hidden="true" />
                <span className="min-w-0 truncate">{option.label}</span>
                <span className="ml-auto rounded-full bg-background/20 px-2 py-0.5 text-[11px]">
                  {summary?.counts[option.type] ?? 0}
                </span>
              </button>
            ))}
          </div>

          <textarea
            value={message}
            disabled={!isSignedIn || !isWindowOpen}
            onChange={(event) => setMessage(event.target.value)}
            placeholder="Add context for moderators or the community"
            className="mt-3 min-h-24 w-full resize-none rounded-lg bg-background/70 px-3 py-2 text-sm outline-none ring-1 ring-border/25 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand disabled:cursor-not-allowed disabled:opacity-55"
            maxLength={500}
          />

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs leading-5 text-muted-foreground">
              {isWindowOpen
                ? "Choose one signal. You can update it while the window is open."
                : "Signals are read-only now. You can still mark yourself affected or report later."}
            </p>
            {isSignedIn ? (
              <Button
                type="button"
                size="sm"
                disabled={!isWindowOpen || isSaving}
                onClick={() => void submitSignal()}
                className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
              >
                <Icon
                  icon={
                    isSaving
                      ? "material-symbols:progress-activity"
                      : "material-symbols:send-rounded"
                  }
                  className={cn("size-4", isSaving ? "animate-spin" : "")}
                  aria-hidden="true"
                />
                {summary?.my_signal ? "Update signal" : "Send signal"}
              </Button>
            ) : (
              <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
                <Button size="sm" className="bg-brand text-primary-foreground hover:bg-brand/90">
                  Sign in to signal
                </Button>
              </SignInButton>
            )}
          </div>

          {statusMessage ? (
            <p className="mt-3 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
              {statusMessage}
            </p>
          ) : null}
          {errorMessage ? (
            <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
              {errorMessage}
            </p>
          ) : null}
        </div>

        <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-brand">
            People who signaled
          </p>
          <div className="mt-3 space-y-2">
            {isLoading ? (
              <p className="text-sm font-semibold text-muted-foreground">
                Loading signals
              </p>
            ) : null}
            {!isLoading && !summary?.recent_signals.length ? (
              <p className="text-sm leading-6 text-muted-foreground">
                No community signals yet.
              </p>
            ) : null}
            {summary?.recent_signals.map((signal) => (
              <div
                key={signal.id}
                className="rounded-lg bg-background/60 p-2.5 ring-1 ring-border/20 dark:ring-white/8"
              >
                <div className="flex items-start gap-2">
                  <UserAvatar
                    imageUrl={signal.user_avatar_url ?? undefined}
                    name={signal.user_display_name}
                    size="sm"
                  />
                  <div className="min-w-0">
                    {signal.user_handle ? (
                      <Link
                        href={`/profiles/${signal.user_handle}`}
                        className="block truncate text-xs font-bold hover:text-brand"
                      >
                        {signal.user_display_name}
                      </Link>
                    ) : (
                      <p className="truncate text-xs font-bold">
                        {signal.user_display_name}
                      </p>
                    )}
                    <p className="mt-0.5 text-[11px] font-semibold text-brand">
                      {signalLabel(signal.signal_type)}
                    </p>
                  </div>
                </div>
                {signal.message ? (
                  <p className="mt-2 line-clamp-3 text-xs leading-5 text-muted-foreground">
                    {signal.message}
                  </p>
                ) : null}
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function signalLabel(signalType: IssueSignalType) {
  return signalOptions.find((option) => option.type === signalType)?.label ?? signalType;
}

function signalWindowLabel(value: string | null) {
  if (!value) return "Open now";
  const remainingMs = new Date(value).getTime() - Date.now();
  if (remainingMs <= 0) return "Signal window ended";
  const remainingHours = Math.ceil(remainingMs / 3_600_000);
  return `${remainingHours}h left`;
}
