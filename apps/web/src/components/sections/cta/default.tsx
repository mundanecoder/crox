import { ArrowRightIcon } from "lucide-react";
import { Icon } from "@iconify/react";
import Link from "next/link";

import { siteConfig } from "@/config/site";

import { Button } from "../../ui/button";
import { Section } from "../../ui/section";

const steps = [
  {
    title: "Request an issue",
    text: "Start with facts, location, affected people, and why the issue matters.",
    icon: "material-symbols:add-location-alt",
  },
  {
    title: "Add evidence",
    text: "Attach photos, documents, coordinates, surveys, or official replies.",
    icon: "material-symbols:fact-check",
  },
  {
    title: "Get approved",
    text: "Moderators check duplicates, public value, safety, and evidence quality.",
    icon: "material-symbols:verified-user",
  },
  {
    title: "Join action",
    text: "People, lawyers, experts, activists, and moderators work in one room.",
    icon: "material-symbols:groups",
  },
];

export default function CTA() {
  return (
    <Section id="get-started" className="group relative overflow-hidden">
      <div className="relative z-10 mx-auto flex max-w-container flex-col gap-10">
        <div className="mx-auto max-w-4xl text-center">
          <p className="text-sm font-semibold text-brand">Be part of the change</p>
          <h2 className="mt-4 text-3xl font-semibold leading-tight sm:text-5xl sm:leading-tight">
            Start with one real issue. Build pressure with facts.
          </h2>
          <p className="mx-auto mt-5 max-w-2xl text-base font-medium leading-7 text-muted-foreground sm:text-lg">
            Democracy should not end at voting. Croxz gives people a public place
            to raise issues with evidence, review them responsibly, and work
            together until there is a visible path forward.
          </p>
        </div>

        <div className="grid gap-3 md:grid-cols-4">
          {steps.map((step, index) => (
            <div
              key={step.title}
              className="relative rounded-2xl bg-background/70 p-5 ring-1 ring-border/30 dark:ring-white/8"
            >
              {index < steps.length - 1 ? (
                <div className="absolute left-[calc(100%-0.25rem)] top-9 hidden h-px w-4 bg-brand/40 md:block" />
              ) : null}
              <div className="mb-5 flex items-center justify-between">
                <span className="flex size-10 items-center justify-center rounded-xl bg-brand/10 text-brand">
                  <Icon icon={step.icon} className="size-5" aria-hidden="true" />
                </span>
                <span className="text-xs font-semibold text-muted-foreground">
                  0{index + 1}
                </span>
              </div>
              <h3 className="text-base font-semibold text-foreground">
                {step.title}
              </h3>
              <p className="mt-3 text-sm font-medium leading-6 text-muted-foreground">
                {step.text}
              </p>
            </div>
          ))}
        </div>

        <div className="flex flex-col items-center gap-3 text-center">
          <Button size="lg" asChild>
            <Link href={siteConfig.getStartedUrl}>
              Request early access
              <ArrowRightIcon className="size-4" aria-hidden="true" />
            </Link>
          </Button>
          <p className="text-xs font-medium text-muted-foreground">
            Start with one real issue. Build pressure with facts.
          </p>
        </div>
      </div>
      <div className="absolute left-1/2 top-1/2 h-72 w-[720px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand-foreground/30 blur-3xl transition-all duration-500 group-hover:bg-brand-foreground/50" />
    </Section>
  );
}
