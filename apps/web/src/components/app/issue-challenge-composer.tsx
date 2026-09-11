"use client";

import { SignInButton, useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { createIssueChallenge } from "@/lib/crox-issues";

const challengeReasons = [
  "Possible duplicate",
  "Wrong location",
  "False or misleading",
  "Outdated issue",
  "Needs safer wording",
];

export function IssueChallengeComposer({ slug }: { slug: string }) {
  const { getToken, isSignedIn } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [reason, setReason] = useState(challengeReasons[0]);
  const [details, setDetails] = useState("");
  const [evidenceNote, setEvidenceNote] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function submitChallenge(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!isSignedIn) {
      setErrorMessage("Sign in to challenge this issue.");
      return;
    }

    if (details.trim().length < 10) {
      setErrorMessage("Add enough detail for moderators to check this challenge.");
      return;
    }

    setIsSubmitting(true);
    try {
      await createIssueChallenge(
        slug,
        {
          reason: reason.trim(),
          details: details.trim(),
          evidence_note: evidenceNote.trim(),
        },
        getToken,
      );
      setDetails("");
      setEvidenceNote("");
      setIsOpen(false);
      setStatusMessage("Challenge submitted for moderator review.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Challenge could not be submitted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  if (!isSignedIn) {
    return (
      <div className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold">Challenge this issue</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Sign in to report a duplicate, wrong location, or false claim.
            </p>
          </div>
          <SignInButton mode="redirect" forceRedirectUrl={`/issues/${slug}`}>
            <Button type="button" size="sm" variant="secondary">
              <Icon icon="material-symbols:report-rounded" className="size-4" aria-hidden="true" />
              Sign in
            </Button>
          </SignInButton>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold">Challenge this issue</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Flag duplicates, wrong location, false claims, or unsafe wording for review.
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          onClick={() => setIsOpen((current) => !current)}
        >
          <Icon icon="material-symbols:report-rounded" className="size-4" aria-hidden="true" />
          {isOpen ? "Close" : "Challenge"}
        </Button>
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

      {isOpen ? (
        <form className="mt-4 grid gap-3" onSubmit={submitChallenge}>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Reason
            </span>
            <select
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              className="h-10 rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            >
              {challengeReasons.map((option) => (
                <option key={option}>{option}</option>
              ))}
            </select>
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              What should moderators check?
            </span>
            <textarea
              value={details}
              onChange={(event) => setDetails(event.target.value)}
              rows={3}
              placeholder="Explain what is wrong and how moderators can verify it."
              className="w-full resize-none rounded-lg bg-background px-3 py-2.5 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Evidence or source
            </span>
            <input
              value={evidenceNote}
              onChange={(event) => setEvidenceNote(event.target.value)}
              placeholder="Link, document name, room URL, or proof location"
              className="h-10 rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <div className="flex justify-end">
            <Button
              type="submit"
              size="sm"
              disabled={isSubmitting}
              className="bg-brand text-primary-foreground hover:bg-brand/90"
            >
              <Icon
                icon={
                  isSubmitting
                    ? "material-symbols:progress-activity"
                    : "material-symbols:send-rounded"
                }
                className={isSubmitting ? "size-4 animate-spin" : "size-4"}
                aria-hidden="true"
              />
              {isSubmitting ? "Submitting" : "Submit challenge"}
            </Button>
          </div>
        </form>
      ) : null}
    </div>
  );
}
