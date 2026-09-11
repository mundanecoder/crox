"use client";

import { Icon } from "@iconify/react";
import { useState } from "react";

import { Button } from "@/components/ui/button";

export function Article19CommentGate({
  open,
  onCancel,
  onConfirm,
  isSaving = false,
  errorMessage = null,
}: {
  open: boolean;
  onCancel: () => void;
  onConfirm: () => void;
  isSaving?: boolean;
  errorMessage?: string | null;
}) {
  const [understands, setUnderstands] = useState(false);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-[1000] flex items-center justify-center bg-background/55 p-4 backdrop-blur-sm">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="article-19-comment-title"
        className="w-full max-w-lg rounded-xl border border-border/35 bg-background/95 p-5 shadow-2xl shadow-black/30 dark:border-white/10"
      >
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-brand/10 text-brand">
            <Icon icon="material-symbols:gavel-rounded" className="size-5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <p className="text-xs font-black uppercase tracking-[0.16em] text-brand">
              Comment responsibly
            </p>
            <h2 id="article-19-comment-title" className="mt-1 text-lg font-bold">
              Check Article 19(2) before posting
            </h2>
          </div>
        </div>

        <p className="mt-4 text-sm leading-6 text-muted-foreground">
          Croxz respects freedom of speech and expression under Article 19(1)(a)
          of the Constitution of India. Your comment must also respect the
          reasonable restrictions recognized under Article 19(2).
        </p>

        <div className="mt-4 grid gap-2 rounded-xl bg-muted/20 p-3 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8 sm:grid-cols-2">
          {[
            "Sovereignty and integrity of India",
            "Security of the State",
            "Friendly relations with foreign States",
            "Public order",
            "Decency or morality",
            "Contempt of court",
            "Defamation",
            "Incitement to an offence",
          ].map((item) => (
            <span key={item} className="flex gap-2">
              <Icon icon="material-symbols:check-small-rounded" className="mt-0.5 size-4 shrink-0 text-brand" aria-hidden="true" />
              {item}
            </span>
          ))}
        </div>

        <div className="mt-3 rounded-xl bg-brand/5 p-3 text-xs leading-5 text-muted-foreground ring-1 ring-brand/15">
          <p className="font-black uppercase tracking-[0.14em] text-brand">
            Know your rights
          </p>
          <p className="mt-1">
            Source: Article 19 and Article 19(2), Constitution of India,
            Legislative Department, Ministry of Law and Justice, Government of
            India.
          </p>
          <a
            href="https://legislative.gov.in/documents/constitution-of-india/constitution-of-india-AjN2EjMtQWa?pageTitle=Constitution-of-India"
            target="_blank"
            rel="noreferrer"
            className="mt-2 inline-flex items-center gap-1 font-black text-brand transition hover:text-brand/80"
          >
            Open official source
            <Icon
              icon="material-symbols:open-in-new-rounded"
              className="size-3.5"
              aria-hidden="true"
            />
          </a>
        </div>

        <label className="mt-4 flex cursor-pointer items-start gap-3 rounded-xl bg-background p-3 ring-1 ring-border/25 dark:ring-white/8">
          <input
            type="checkbox"
            checked={understands}
            onChange={(event) => setUnderstands(event.target.checked)}
            className="mt-1 size-4 cursor-pointer accent-[var(--brand)]"
          />
          <span className="text-sm font-semibold leading-6">
            I understand these Article 19(2) limits and agree to follow them in
            this comment and in my future comments, replies, and interactions on
            Croxz.
          </span>
        </label>

        {errorMessage ? (
          <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
            {errorMessage}
          </p>
        ) : null}

        <div className="mt-5 flex justify-end gap-2">
          <Button
            type="button"
            variant="ghost"
            className="rounded-lg"
            disabled={isSaving}
            onClick={() => {
              setUnderstands(false);
              onCancel();
            }}
          >
            Cancel
          </Button>
          <Button
            type="button"
            className="rounded-lg bg-brand text-primary-foreground hover:bg-brand/90"
            disabled={!understands || isSaving}
            onClick={() => {
              setUnderstands(false);
              onConfirm();
            }}
          >
            {isSaving ? (
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            ) : null}
            {isSaving ? "Saving" : "Continue"}
          </Button>
        </div>
      </section>
    </div>
  );
}
