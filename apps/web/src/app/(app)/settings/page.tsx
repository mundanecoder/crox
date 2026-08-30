"use client";

import { Icon } from "@iconify/react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { ThemeCustomizer } from "@/components/ui/theme-customizer";

const settingsSections = [
  {
    title: "Account",
    icon: "material-symbols:person-rounded",
    rows: ["Public username", "District and state", "Language preferences"],
  },
  {
    title: "Feed routing",
    icon: "material-symbols:tune-rounded",
    rows: ["Issue topics", "State and district priority", "Hide resolved rooms"],
  },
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
    title: "Privacy",
    icon: "material-symbols:lock-rounded",
    rows: ["Location visibility", "Evidence attribution", "Blocked users"],
  },
];

const specialRoleDescriptions: Record<string, string> = {
  Lawyer: "Legal support for notices, RTI, public complaints and rights guidance.",
  Journalist: "Media support for verified public-interest coverage.",
  "Subject expert": "Technical or domain review for evidence and public claims.",
  "NGO / volunteer": "Ground support, coordination and affected-person outreach.",
  "Local verifier": "Local checks, fresh evidence and place-level confirmation.",
};

export default function SettingsPage() {
  const [isThemeOpen, setIsThemeOpen] = useState(false);
  const [roleInterest, setRoleInterest] = useState<string | null>(null);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-3.5 backdrop-blur-xl dark:border-white/8">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-brand">Settings</p>
        <h1 className="mt-1 font-serif text-xl font-semibold">Control how Crox works for you.</h1>
      </header>

      <div className="space-y-3 px-4 py-4 pb-24">
        <section className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:palette-rounded" className="size-4 shrink-0" aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-sm font-semibold">Theme</h2>
                <p className="mt-1 text-[13px] leading-5 text-muted-foreground">
                  Change color, corner style, and light or dark mode. Your choice is saved on this device.
                </p>
              </div>
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              className="shrink-0 rounded-lg"
              onClick={() => setIsThemeOpen(true)}
            >
              <Icon icon="material-symbols:palette-rounded" className="size-4 shrink-0" aria-hidden="true" />
              Open theme controls
            </Button>
          </div>
        </section>

        {settingsSections.map((section) => {
          const isTrustSection = section.title === "Trust and roles";

          return (
            <section
              key={section.title}
              className="rounded-xl bg-muted/18 p-3.5 ring-1 ring-border/20 dark:ring-white/8"
            >
              <div className="mb-3 flex items-center gap-2">
                <Icon icon={section.icon} className="size-4 shrink-0 text-brand" aria-hidden="true" />
                <h2 className="text-sm font-semibold">{section.title}</h2>
              </div>
              {isTrustSection ? (
                <p className="mb-3 text-[13px] leading-5 text-muted-foreground">
                  Special role verification is coming later. You can raise your hand
                  now; no application is submitted yet.
                </p>
              ) : null}
              <div className="divide-y divide-border/20 overflow-hidden rounded-lg bg-background/58 ring-1 ring-border/20 dark:divide-white/8 dark:ring-white/8">
                {section.rows.map((row) => (
                  <button
                    key={row}
                    type="button"
                    onClick={() => {
                      if (isTrustSection) {
                        setRoleInterest(row);
                      }
                    }}
                    className="flex min-h-10 w-full items-center justify-between gap-4 px-3 py-2.5 text-left text-[13px] transition hover:bg-muted/35"
                  >
                    <span className="min-w-0">
                      <span className="block font-medium">{row}</span>
                      {isTrustSection ? (
                        <span className="mt-0.5 block text-xs leading-5 text-muted-foreground">
                          {specialRoleDescriptions[row] ?? "Verified civic support role."}
                        </span>
                      ) : null}
                    </span>
                    <span className="inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold text-muted-foreground ring-1 ring-border/20">
                      {isTrustSection ? "Raise hand" : "Configure"}
                      {isTrustSection ? (
                        <Icon
                          icon="material-symbols:waving-hand-outline-rounded"
                          className="size-3.5"
                          aria-hidden="true"
                        />
                      ) : null}
                    </span>
                  </button>
                ))}
              </div>
              {isTrustSection && roleInterest ? (
                <p className="mt-3 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand ring-1 ring-brand/20">
                  Interest noted for {roleInterest}. Full verification questions and
                  proof upload will be added later.
                </p>
              ) : null}
            </section>
          );
        })}

        <Button variant="secondary" size="sm" className="w-full rounded-lg">
          Export my data
        </Button>
      </div>
      <ThemeCustomizer isOpen={isThemeOpen} onClose={() => setIsThemeOpen(false)} />
    </>
  );
}
