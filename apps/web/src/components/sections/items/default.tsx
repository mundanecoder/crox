import { Icon } from "@iconify/react";

import { Section } from "../../ui/section";
import { CivicOrbitArt } from "./civic-orbit-art";

const items = [
  {
    title: "Issue rooms",
    description: "Posts and debates stay attached to approved public issues.",
    icon: "material-symbols:forum",
  },
  {
    title: "Evidence review",
    description: "Images, coordinates, surveys, documents, and claims are organized.",
    icon: "material-symbols:fact-check",
  },
  {
    title: "Location scope",
    description: "Issues can be national, state, district, or more local.",
    icon: "material-symbols:map",
  },
  {
    title: "Human moderation",
    description: "Moderators approve issues, check duplicates, and explain decisions.",
    icon: "material-symbols:admin-panel-settings",
  },
  {
    title: "AI assistance",
    description: "AI helps flag spam, abuse, duplicates, and missing context.",
    icon: "material-symbols:smart-toy",
  },
  {
    title: "Special roles",
    description: "Lawyers, activists, and experts can support rooms after checks.",
    icon: "material-symbols:groups",
  },
  {
    title: "Discussion streams",
    description: "Moderators and admins can host focused live issue discussions.",
    icon: "material-symbols:live-tv",
  },
  {
    title: "Accountability path",
    description: "Each room tracks status, public response, and what changed.",
    icon: "material-symbols:gavel",
  },
];

export default function Items() {
  return (
    <Section id="rooms">
      <div className="mx-auto flex max-w-container flex-col items-center gap-6 sm:gap-20">
        <div className="mx-auto max-w-3xl text-center">
          <div className="inline-flex items-center gap-3 pb-3 before:h-px before:w-8 before:bg-linear-to-r before:from-transparent before:to-brand/50 after:h-px after:w-8 after:bg-linear-to-l after:from-transparent after:to-brand/50">
            <span className="inline-flex bg-linear-to-r from-brand to-foreground bg-clip-text text-sm font-medium text-transparent">
              Coordinated civic rooms
            </span>
          </div>
          <h2 className="from-foreground via-brand-foreground to-foreground bg-linear-to-r bg-[length:200%_auto] bg-clip-text text-3xl font-semibold leading-tight text-transparent sm:text-5xl sm:leading-tight">
            Built for people working on one public issue together.
          </h2>
          <p className="mx-auto mt-5 max-w-2xl text-lg font-medium text-muted-foreground">
            Croxz connects affected people, citizens, moderators, lawyers,
            experts, activists, journalists, evidence, and public updates around
            the same issue room until the record is clear and the next action is
            visible.
          </p>
        </div>

        <CivicOrbitArt />

        <div className="grid auto-rows-fr grid-cols-2 gap-0 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4">
          {items.map((item) => (
            <div
              key={item.title}
              className="p-4 transition-colors hover:bg-accent sm:rounded-xl sm:bg-background sm:ring-1 sm:ring-border/30 sm:dark:ring-white/8"
            >
              <h3 className="flex items-center gap-2 text-sm font-semibold">
                <Icon icon={item.icon} className="size-5 shrink-0 text-brand" aria-hidden="true" />
                {item.title}
              </h3>
              <p className="mt-3 text-sm font-medium leading-6 text-muted-foreground">
                {item.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </Section>
  );
}
