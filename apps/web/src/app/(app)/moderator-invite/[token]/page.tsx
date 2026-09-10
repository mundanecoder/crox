"use client";

import { useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  acceptModeratorInvitation,
  getModeratorInvitation,
} from "@/lib/crox-moderator-invitations";
import type { ModeratorInvitation } from "@/lib/crox-admin";

export default function ModeratorInvitePage() {
  const params = useParams<{ token: string }>();
  const { getToken } = useAuth();
  const { user } = useUser();
  const [invitation, setInvitation] = useState<ModeratorInvitation | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [form, setForm] = useState({
    fullName: "",
    location: "",
    reason: "",
    experience: "",
    affiliation: "",
    conflictOfInterest: "",
    agreesEvidenceRules: false,
    agreesConflictRules: false,
    agreesAuditLog: false,
    agreesRemoval: false,
  });

  useEffect(() => {
    let cancelled = false;

    async function loadInvitation() {
      setIsLoading(true);
      setErrorMessage(null);
      try {
        const nextInvitation = await getModeratorInvitation(params.token, getToken);
        if (cancelled) return;
        setInvitation(nextInvitation);
        setForm((current) => ({
          ...current,
          fullName: current.fullName || user?.fullName || user?.firstName || "",
          location:
            current.location ||
            [nextInvitation.district, nextInvitation.state].filter(Boolean).join(", "),
        }));
      } catch (error) {
        if (cancelled) return;
        setErrorMessage(
          error instanceof Error
            ? error.message
            : "Moderator invitation could not be loaded.",
        );
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }

    void loadInvitation();
    return () => {
      cancelled = true;
    };
  }, [getToken, params.token, user?.firstName, user?.fullName]);

  async function submitAcceptance(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (
      !form.agreesEvidenceRules ||
      !form.agreesConflictRules ||
      !form.agreesAuditLog ||
      !form.agreesRemoval
    ) {
      setErrorMessage("Accept all moderator responsibility rules before submitting.");
      return;
    }

    setIsSubmitting(true);
    try {
      const updatedInvitation = await acceptModeratorInvitation(
        params.token,
        {
          full_name: form.fullName,
          location: form.location,
          reason: form.reason,
          experience: form.experience,
          affiliation: form.affiliation || null,
          conflict_of_interest: form.conflictOfInterest,
          agrees_evidence_rules: form.agreesEvidenceRules,
          agrees_conflict_rules: form.agreesConflictRules,
          agrees_audit_log: form.agreesAuditLog,
          agrees_removal: form.agreesRemoval,
        },
        getToken,
      );
      setInvitation(updatedInvitation);
      setStatusMessage("Invitation accepted. An admin will review and activate access.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Moderator invitation could not be accepted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
          Moderator invite
        </p>
        <h1 className="mt-1 font-serif text-2xl font-semibold">
          Accept moderation responsibility.
        </h1>
      </header>

      <section className="space-y-4 px-4 py-5 pb-24">
        {errorMessage ? (
          <div className="rounded-xl bg-destructive/10 p-4 text-sm font-semibold text-destructive ring-1 ring-destructive/20">
            {errorMessage}
          </div>
        ) : null}
        {statusMessage ? (
          <div className="rounded-xl bg-brand/10 p-4 text-sm font-semibold text-brand ring-1 ring-brand/20">
            {statusMessage}
          </div>
        ) : null}
        {isLoading ? (
          <div className="rounded-xl bg-muted/20 p-5 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            Loading invitation...
          </div>
        ) : null}
        {!isLoading && invitation ? (
          <form className="space-y-4" onSubmit={submitAcceptance}>
            <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex items-start gap-3">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                  <Icon icon="material-symbols:admin-panel-settings-rounded" className="size-5" aria-hidden="true" />
                </span>
                <div>
                  <h2 className="text-sm font-bold">
                    {invitation.state}
                    {invitation.district ? ` / ${invitation.district}` : ""} moderator
                  </h2>
                  <p className="mt-1 text-sm leading-6 text-muted-foreground">
                    This invite gives access only after admin review. Your actions will
                    be scoped to the assigned area and recorded in audit logs.
                  </p>
                </div>
              </div>
            </section>

            <section className="grid gap-3 rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
              <InviteInput
                label="Full name"
                value={form.fullName}
                onChange={(value) => setForm((current) => ({ ...current, fullName: value }))}
              />
              <InviteInput
                label="Location"
                value={form.location}
                onChange={(value) => setForm((current) => ({ ...current, location: value }))}
              />
              <InviteTextarea
                label="Why do you want to moderate?"
                value={form.reason}
                onChange={(value) => setForm((current) => ({ ...current, reason: value }))}
              />
              <InviteTextarea
                label="Relevant local knowledge or experience"
                value={form.experience}
                onChange={(value) => setForm((current) => ({ ...current, experience: value }))}
              />
              <InviteTextarea
                label="Affiliation, if any"
                value={form.affiliation}
                onChange={(value) => setForm((current) => ({ ...current, affiliation: value }))}
              />
              <InviteTextarea
                label="Conflict of interest declaration"
                value={form.conflictOfInterest}
                onChange={(value) =>
                  setForm((current) => ({ ...current, conflictOfInterest: value }))
                }
              />
            </section>

            <section className="space-y-2 rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
              <InviteCheck
                checked={form.agreesEvidenceRules}
                label="I will follow Croxz evidence and safety rules."
                onChange={(checked) =>
                  setForm((current) => ({ ...current, agreesEvidenceRules: checked }))
                }
              />
              <InviteCheck
                checked={form.agreesConflictRules}
                label="I will not moderate issues where I have a direct conflict."
                onChange={(checked) =>
                  setForm((current) => ({ ...current, agreesConflictRules: checked }))
                }
              />
              <InviteCheck
                checked={form.agreesAuditLog}
                label="I understand moderator actions are audited."
                onChange={(checked) =>
                  setForm((current) => ({ ...current, agreesAuditLog: checked }))
                }
              />
              <InviteCheck
                checked={form.agreesRemoval}
                label="I understand admin can remove moderator access."
                onChange={(checked) =>
                  setForm((current) => ({ ...current, agreesRemoval: checked }))
                }
              />
            </section>

            <div className="flex flex-wrap justify-end gap-2">
              <Button type="button" variant="secondary" asChild>
                <Link href="/feed">Back to Croxz</Link>
              </Button>
              <Button
                disabled={isSubmitting || invitation.status !== "pending"}
                className="bg-brand text-primary-foreground hover:bg-brand/90"
              >
                {isSubmitting ? "Submitting..." : "Accept moderator invitation"}
              </Button>
            </div>
          </form>
        ) : null}
      </section>
    </>
  );
}

function InviteInput({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block space-y-1.5">
      <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-10 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
      />
    </label>
  );
}

function InviteTextarea({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="block space-y-1.5">
      <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </span>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        rows={3}
        className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
      />
    </label>
  );
}

function InviteCheck({
  checked,
  label,
  onChange,
}: {
  checked: boolean;
  label: string;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex items-start gap-2 text-sm font-medium leading-6 text-muted-foreground">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-1 size-4 accent-brand"
      />
      {label}
    </label>
  );
}
