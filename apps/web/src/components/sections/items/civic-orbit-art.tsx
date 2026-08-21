import { Icon } from "@iconify/react";

const participants = [
  {
    label: "Citizen",
    icon: "material-symbols:person-pin-circle",
    className: "left-[11%] top-[45%] size-10",
  },
  {
    label: "Moderator",
    icon: "material-symbols:admin-panel-settings",
    className: "left-[29%] top-[22%] size-12",
  },
  {
    label: "Lawyer",
    icon: "material-symbols:gavel",
    className: "right-[22%] top-[23%] size-14",
  },
  {
    label: "Surveyor",
    icon: "material-symbols:fact-check",
    className: "right-[10%] top-[16%] size-9",
  },
  {
    label: "Reporter",
    icon: "material-symbols:campaign",
    className: "right-[33%] bottom-[20%] size-11",
  },
  {
    label: "Local",
    icon: "material-symbols:location-on",
    className: "left-[9%] bottom-[18%] size-9",
  },
];

const stageLabels = [
  {
    label: "REQUEST",
    icon: "material-symbols:add-location-alt",
    className: "left-[12%] top-[8%] opacity-35",
  },
  {
    label: "VERIFY",
    icon: "material-symbols:verified-user",
    className: "left-[12%] top-[43%]",
  },
  {
    label: "DISCUSS",
    icon: "material-symbols:forum",
    className: "right-[10%] top-[44%]",
  },
  {
    label: "RESOLVE",
    icon: "material-symbols:task-alt",
    className: "right-[12%] bottom-[9%] opacity-35",
  },
];

export function CivicOrbitArt() {
  return (
    <div className="relative mx-auto flex min-h-[330px] w-full max-w-4xl items-center justify-center overflow-hidden px-4">
      <div className="absolute inset-x-10 top-1/2 h-px bg-linear-to-r from-transparent via-brand/35 to-transparent" />
      <div className="absolute left-1/2 top-1/2 size-[420px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand/10 blur-3xl" />
      <div className="absolute left-[18%] top-[20%] size-56 rounded-full border border-dashed border-brand/20" />
      <div className="absolute left-[34%] top-[18%] size-64 rounded-full border border-dashed border-brand/25" />
      <div className="absolute right-[20%] top-[21%] size-56 rounded-full border border-dashed border-brand/20" />
      <div className="absolute right-[7%] top-[18%] size-52 rounded-full border border-dashed border-brand/20" />

      {stageLabels.map((stage) => (
        <div
          key={stage.label}
          className={`absolute h-10 w-40 rounded-lg border border-white/10 bg-muted/45 text-center text-[11px] font-semibold tracking-[0.22em] text-muted-foreground shadow-xl ${stage.className}`}
        >
          <span className="flex h-full items-center justify-center gap-2">
            <Icon icon={stage.icon} className="size-4 text-brand" aria-hidden="true" />
            {stage.label}
          </span>
        </div>
      ))}

      {participants.map((participant, index) => (
        <div
          key={participant.label}
          className={`absolute rounded-full border border-white/10 bg-linear-to-br from-foreground/35 to-muted shadow-xl ${participant.className}`}
          title={participant.label}
        >
          <span className="flex h-full w-full items-center justify-center rounded-full bg-background/30 text-foreground/75 backdrop-blur-sm">
            <Icon
              icon={participant.icon}
              className="size-[58%] text-brand"
              aria-label={participant.label}
            />
          </span>
          <span
            className="absolute inset-0 rounded-full bg-brand/15 blur-md"
            style={{ animationDelay: `${index * 120}ms` }}
          />
        </div>
      ))}

      <div className="relative z-10 flex size-20 items-center justify-center rounded-2xl border border-white/10 bg-brand/20 shadow-[0_0_80px_var(--brand-foreground)] backdrop-blur-md">
        <Icon icon="material-symbols:hub" className="size-10 text-brand" aria-label="Issue hub" />
      </div>
    </div>
  );
}
