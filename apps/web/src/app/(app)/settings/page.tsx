"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { ThemeCustomizer } from "@/components/ui/theme-customizer";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  updateCurrentUserSettings,
  type UserSettingsPayload,
} from "@/lib/crox-user-settings";
import type { CroxUser } from "@/lib/crox-permissions";

type SettingsForm = UserSettingsPayload;

const futureSettings = [
  {
    title: "Notifications",
    icon: "material-symbols:notifications-rounded",
    rows: ["Issue room updates", "Moderator decisions", "Live discussion reminders"],
  },
  {
    title: "Credits",
    icon: "material-symbols:credit-card-rounded",
    rows: ["Daily participation limit", "Trusted activity score", "Evidence quality rewards"],
  },
  {
    title: "Trust and roles",
    icon: "material-symbols:verified-user-rounded",
    rows: ["Lawyer", "Journalist", "Subject expert", "NGO / volunteer", "Local verifier"],
  },
  {
    title: "Safety",
    icon: "material-symbols:block-rounded",
    rows: ["Blocked users", "Evidence attribution", "Data export"],
  },
];

export default function SettingsPage() {
  const { getToken } = useAuth();
  const { user, isLoading, error: userLoadError, refresh } = useCurrentCroxUser();
  const [isThemeOpen, setIsThemeOpen] = useState(false);
  const [draftForm, setDraftForm] = useState<SettingsForm | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<{ kind: "success" | "error"; text: string } | null>(
    null,
  );
  const form = draftForm ?? settingsFromUser(user);

  const usernameChangeLockedUntil = useMemo(() => {
    if (!user || !user.username_updated_at) return null;
    const date = new Date(user.username_updated_at);
    date.setDate(date.getDate() + 30);
    if (date <= new Date()) return null;
    return date;
  }, [user]);

  const hasChanges = useMemo(() => {
    if (!user) return false;
    return JSON.stringify(form) !== JSON.stringify(settingsFromUser(user));
  }, [form, user]);
  const saveDisabledReason = !user
    ? "Account settings are still loading."
    : !hasChanges
      ? "Change a setting to save."
      : null;

  function updateDraft(patch: Partial<SettingsForm>) {
    setDraftForm((current) => ({
      ...settingsFromUser(user),
      ...current,
      ...patch,
    }));
  }

  async function saveSettings() {
    if (!user) return;
    setIsSaving(true);
    setMessage(null);

    try {
      await updateCurrentUserSettings(
        {
          ...form,
          username: form.username?.trim().toLowerCase() || null,
        },
        getToken,
      );
      await refresh();
      setDraftForm(null);
      setMessage({ kind: "success", text: "Settings saved." });
    } catch (error) {
      setMessage({
        kind: "error",
        text: error instanceof Error ? error.message : "Settings could not be saved.",
      });
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-3.5 backdrop-blur-xl dark:border-white/8">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand">Settings</p>
        <h1 className="mt-1 font-serif text-xl font-semibold">Control your account and public profile.</h1>
      </header>

      <div className="space-y-3 px-4 py-4 pb-24">
        {message ? (
          <p
            className={`rounded-lg px-3 py-2 text-sm font-semibold ring-1 ${
              message.kind === "success"
                ? "bg-brand/10 text-brand ring-brand/20"
                : "bg-destructive/10 text-destructive ring-destructive/20"
            }`}
            role="status"
          >
            {message.text}
          </p>
        ) : null}

        {userLoadError ? (
          <p
            className="rounded-lg bg-destructive/10 px-3 py-2 text-sm font-semibold text-destructive ring-1 ring-destructive/20"
            role="alert"
          >
            {userLoadError} Refresh after the account schema is migrated.
          </p>
        ) : null}

        <section className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <SettingIcon icon="material-symbols:palette-rounded" />
              <div>
                <h2 className="text-sm font-semibold">Theme</h2>
                <p className="mt-1 text-[13px] leading-5 text-muted-foreground">
                  Color, corner style, and light or dark mode are saved on this device.
                </p>
              </div>
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              className="shrink-0 cursor-pointer rounded-lg"
              onClick={() => setIsThemeOpen(true)}
            >
              <Icon icon="material-symbols:palette-rounded" className="size-4 shrink-0" aria-hidden="true" />
              Open theme controls
            </Button>
          </div>
        </section>

        <section className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8">
          <div className="mb-4 flex items-start gap-3">
            <SettingIcon icon="material-symbols:person-rounded" />
            <div>
              <h2 className="text-sm font-semibold">Account</h2>
              <p className="mt-1 text-[13px] leading-5 text-muted-foreground">
                Your username is always public. It can be changed once every 30 days.
              </p>
            </div>
          </div>

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Public username
            </span>
            <input
              value={form.username ?? ""}
              disabled={isLoading || Boolean(usernameChangeLockedUntil)}
              onChange={(event) =>
                updateDraft({
                  username: event.target.value,
                })
              }
              className="h-10 w-full max-w-md rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-60"
            />
          </label>
          {usernameChangeLockedUntil ? (
            <p className="mt-2 text-xs font-semibold text-muted-foreground">
              Next username change available on {formatDate(usernameChangeLockedUntil)}.
            </p>
          ) : null}

          <label className="mt-4 block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Profile visibility
            </span>
            <select
              value={form.profile_visibility}
              onChange={(event) =>
                updateDraft({
                  profile_visibility:
                    event.target.value === "private" ? "private" : "public",
                })
              }
              className="h-10 w-full max-w-md cursor-pointer rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition focus:ring-brand"
            >
              <option value="public">Public</option>
              <option value="private">Private</option>
            </select>
            <span className="block max-w-xl text-xs leading-5 text-muted-foreground">
              Private hides your public profile details, contribution summary, and
              issue rooms from other visitors. Your username stays reserved.
            </span>
          </label>
        </section>

        <section className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8">
          <div className="mb-4 flex items-start gap-3">
            <SettingIcon icon="material-symbols:lock-rounded" />
            <div>
              <h2 className="text-sm font-semibold">Public profile privacy</h2>
              <p className="mt-1 text-[13px] leading-5 text-muted-foreground">
                Choose what appears on your public profile. Your username and public issue rooms stay visible.
              </p>
            </div>
          </div>

          <div className="divide-y divide-border/20 overflow-hidden rounded-lg bg-background/58 ring-1 ring-border/20 dark:divide-white/8 dark:ring-white/8">
            <PrivacyToggle
              title="Show actual name"
              detail="Controls the Clerk display name on your public profile. If hidden, your username is shown instead."
              checked={form.show_display_name_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_display_name_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show email"
              detail="Hidden unless you turn this on."
              checked={form.show_email_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_email_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show state and district"
              detail="Controls your public location line."
              checked={form.show_location_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_location_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show languages"
              detail="Controls the languages panel on your profile."
              checked={form.show_languages_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_languages_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show focus areas"
              detail="Controls the topics panel on your profile."
              checked={form.show_topics_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_topics_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show participation intent"
              detail="Controls whether your broad participation type is public."
              checked={form.show_participation_intent_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_participation_intent_on_profile: checked,
                })
              }
            />
            <PrivacyToggle
              title="Show help note"
              detail="Controls your profile introduction text."
              checked={form.show_help_note_on_profile}
              onChange={(checked) =>
                updateDraft({
                  show_help_note_on_profile: checked,
                })
              }
            />
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-semibold text-muted-foreground">
              {saveDisabledReason ?? "Unsaved changes are ready."}
            </p>
            <div className="flex flex-wrap justify-end gap-2">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={!user || !hasChanges || isSaving}
              onClick={() => setDraftForm(null)}
              className="cursor-pointer disabled:cursor-not-allowed"
            >
              Reset
            </Button>
            <Button
              type="button"
              size="sm"
              disabled={!user || !hasChanges || isSaving}
              onClick={() => void saveSettings()}
              className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
            >
              <Icon
                icon={
                  isSaving
                    ? "material-symbols:progress-activity"
                    : "material-symbols:save-rounded"
                }
                className={`size-4 ${isSaving ? "animate-spin" : ""}`}
                aria-hidden="true"
              />
              Save changes
            </Button>
            </div>
          </div>
        </section>

        {futureSettings.map((section) => (
          <section
            key={section.title}
            className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8"
          >
            <div className="mb-3 flex items-center gap-2">
              <Icon icon={section.icon} className="size-4 shrink-0 text-brand" aria-hidden="true" />
              <h2 className="text-sm font-semibold">{section.title}</h2>
              <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground">
                Later
              </span>
            </div>
            <div className="divide-y divide-border/20 overflow-hidden rounded-lg bg-background/58 ring-1 ring-border/20 dark:divide-white/8 dark:ring-white/8">
              {section.rows.map((row) => (
                <div
                  key={row}
                  className="flex min-h-10 w-full items-center justify-between gap-4 px-3 py-2.5 text-left text-[13px] opacity-70"
                >
                  <span className="min-w-0 font-medium">{row}</span>
                  <span className="inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold text-muted-foreground ring-1 ring-border/20">
                    Planned
                  </span>
                </div>
              ))}
            </div>
          </section>
        ))}
      </div>
      <ThemeCustomizer isOpen={isThemeOpen} onClose={() => setIsThemeOpen(false)} />
    </>
  );
}

function PrivacyToggle({
  checked,
  detail,
  onChange,
  title,
}: {
  checked: boolean;
  detail: string;
  onChange: (checked: boolean) => void;
  title: string;
}) {
  return (
    <label className="flex cursor-pointer items-center justify-between gap-4 px-3 py-3 transition hover:bg-muted/45">
      <span className="min-w-0">
        <span className="block text-sm font-semibold">{title}</span>
        <span className="mt-0.5 block text-xs leading-5 text-muted-foreground">
          {detail}
        </span>
      </span>
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="size-4 shrink-0 cursor-pointer accent-brand"
      />
    </label>
  );
}

function SettingIcon({ icon }: { icon: string }) {
  return (
    <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
      <Icon icon={icon} className="size-4 shrink-0" aria-hidden="true" />
    </div>
  );
}

function settingsFromUser(user: CroxUser | null): SettingsForm {
  return {
    username: user?.username ?? "",
    profile_visibility: user?.profile_visibility ?? "public",
    show_display_name_on_profile: user?.show_display_name_on_profile ?? true,
    show_email_on_profile: user?.show_email_on_profile ?? false,
    show_location_on_profile: user?.show_location_on_profile ?? true,
    show_languages_on_profile: user?.show_languages_on_profile ?? true,
    show_topics_on_profile: user?.show_topics_on_profile ?? true,
    show_participation_intent_on_profile:
      user?.show_participation_intent_on_profile ?? true,
    show_help_note_on_profile: user?.show_help_note_on_profile ?? true,
  };
}

function formatDate(value: Date) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(value);
}
