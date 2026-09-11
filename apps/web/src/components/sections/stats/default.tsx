import { Icon } from "@iconify/react";

import { siteConfig } from "@/config/site";

import { Section } from "../../ui/section";

const icons = [
  "material-symbols:campaign",
  "material-symbols:folder-copy",
  "material-symbols:verified-user",
  "material-symbols:map",
];

const outcomes = [
  "Issue room",
  "Evidence trail",
  "Moderator review",
  "Public pressure",
];

export default function Stats() {
  return (
    <Section id="trust">
      <div className="mx-auto max-w-container">
        <div className="grid gap-10 lg:grid-cols-[0.78fr_1.22fr] lg:items-end">
          <div>
            <div className="inline-flex items-center gap-3 pb-3 before:h-px before:w-8 before:bg-linear-to-r before:from-transparent before:to-brand/50">
              <span className="inline-flex bg-linear-to-r from-brand to-foreground bg-clip-text text-sm font-medium text-transparent">
                Why Croxz exists
              </span>
            </div>
            <h2 className="max-w-xl text-3xl font-semibold leading-tight text-foreground sm:text-5xl sm:leading-tight">
              Turn public anger into a public record.
            </h2>
          </div>

          <p className="max-w-2xl text-base font-medium leading-7 text-muted-foreground sm:text-lg">
            People already raise their voice online. The problem is what happens
            next: proof gets buried, responsibility stays unclear, and the issue
            disappears. Croxz gives that energy a structure that can be checked,
            joined, and acted on.
          </p>
        </div>

        <div className="mt-12 grid gap-3 md:grid-cols-2">
          {siteConfig.reasons.map((item, index) => (
            <div
              key={item.title}
              className="group relative overflow-hidden rounded-2xl bg-background/65 p-5 ring-1 ring-border/30 transition duration-300 hover:-translate-y-1 hover:bg-muted/25 dark:ring-white/8"
            >
              <div className="absolute inset-x-0 top-0 h-px bg-linear-to-r from-transparent via-brand/50 to-transparent opacity-0 transition-opacity group-hover:opacity-100" />
              <div className="mb-5 flex items-center justify-between gap-4">
                <span className="flex size-10 items-center justify-center rounded-xl bg-brand/10 text-brand ring-1 ring-brand/15">
                  <Icon icon={icons[index]} className="size-5" aria-hidden="true" />
                </span>
                <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-brand">
                  {outcomes[index]}
                </span>
              </div>
              <h3 className="max-w-xl text-xl font-semibold leading-tight text-foreground">
                {item.title}
              </h3>
              <p className="mt-3 text-sm font-medium leading-6 text-muted-foreground">
                {item.description}
              </p>
            </div>
          ))}
        </div>

        <div className="mt-4 rounded-2xl bg-brand/10 p-5 ring-1 ring-brand/25">
          <p className="max-w-4xl text-base font-semibold leading-7 text-foreground">
            Croxz is not built to make people shout louder. It is built to make
            public problems harder to ignore.
          </p>
        </div>
      </div>
    </Section>
  );
}
