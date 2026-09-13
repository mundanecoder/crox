"use client";

import { Icon } from "@iconify/react";

import { cn } from "@/lib/utils";

export function IssueBylineChoice({
  description,
  showCreatorName,
  userName,
  onChange,
}: {
  description?: string;
  showCreatorName: boolean;
  userName: string;
  onChange: (showCreatorName: boolean) => void;
}) {
  const options = [
    {
      value: false,
      icon: "material-symbols:shield-lock-rounded",
      title: "Post as Croxz user",
      detail: "Your name is hidden on the public room.",
    },
    {
      value: true,
      icon: "material-symbols:account-circle-rounded",
      title: `Show ${userName}`,
      detail: "Your profile name appears after approval.",
    },
  ];

  return (
    <fieldset className="grid gap-2">
      <legend className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
        Public name
      </legend>
      {description ? (
        <p className="text-xs leading-5 text-muted-foreground">{description}</p>
      ) : null}
      <div className="grid gap-2 sm:grid-cols-2">
        {options.map((option) => (
          <button
            key={String(option.value)}
            type="button"
            aria-pressed={showCreatorName === option.value}
            onClick={() => onChange(option.value)}
            className={cn(
              "flex min-h-16 items-start gap-3 rounded-lg px-3 py-2 text-left ring-1 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
              showCreatorName === option.value
                ? "bg-brand/12 text-brand ring-brand/30"
                : "bg-background/72 text-muted-foreground ring-border/20 hover:text-foreground dark:ring-white/8",
            )}
          >
            <Icon icon={option.icon} className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <span className="min-w-0">
              <span className="block text-xs font-bold">{option.title}</span>
              <span className="mt-1 block text-[11px] font-medium leading-4 text-muted-foreground">
                {option.detail}
              </span>
            </span>
          </button>
        ))}
      </div>
    </fieldset>
  );
}
