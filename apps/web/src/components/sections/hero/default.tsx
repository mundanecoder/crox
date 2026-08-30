import { ArrowRightIcon } from "lucide-react";

import { siteConfig } from "@/config/site";

import { Button } from "../../ui/button";
import { Section } from "../../ui/section";
import { IndiaGlobe } from "../india-globe/default";

export default function Hero() {
  return (
    <Section className="fade-bottom relative isolate overflow-visible pt-8 pb-0 sm:pt-12 sm:pb-0 md:pt-14 md:pb-0">
      <div className="relative z-10 mx-auto flex max-w-container flex-col gap-12 pt-0 sm:gap-24">
        <div className="flex flex-col items-center gap-5 text-center sm:gap-8">
          <IndiaGlobe />

          <h1 className="animate-appear from-foreground to-foreground relative z-10 inline-block max-w-5xl bg-linear-to-r bg-clip-text text-4xl font-semibold leading-tight text-transparent drop-shadow-2xl sm:text-5xl sm:leading-tight md:text-7xl md:leading-tight">
            By the people, for the people, until public problems cannot be ignored.
          </h1>

          <p className="text-md animate-appear relative z-10 max-w-[760px] font-medium text-muted-foreground opacity-0 delay-100 sm:text-xl">
            Crox turns public issues into rooms for evidence, help, and action.
            People request issues, moderators verify them, and communities keep
            the public record moving.
          </p>

          <div className="animate-appear relative z-10 flex flex-col justify-center gap-4 opacity-0 delay-300 sm:flex-row">
            <Button size="lg" asChild>
              <a href={siteConfig.getStartedUrl}>
                Get Started
                <ArrowRightIcon className="size-4" aria-hidden="true" />
              </a>
            </Button>
            <Button variant="glow" size="lg" asChild>
              <a href="#rooms">View Issue Room Model</a>
            </Button>
          </div>

          <div className="relative w-full pt-2">
            <div className="animate-appear relative mx-auto max-w-6xl rounded-2xl bg-background/88 p-2 opacity-0 shadow-preview ring-1 ring-border/35 delay-700 dark:ring-white/10">
              <div className="absolute inset-x-20 -top-10 h-56 rounded-full bg-brand-foreground/25 blur-3xl" />
              <div className="relative overflow-hidden rounded-xl bg-card text-left shadow-2xl ring-1 ring-border/25 dark:ring-white/8">
                <div className="grid gap-0">
                  <div className="relative overflow-hidden p-5 sm:p-8">
                    <div className="issue-screen-grid pointer-events-none absolute inset-0 opacity-20" />
                    <div className="relative max-w-3xl">
                      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand">
                        India-wide issue preview
                      </p>
                      <h2 className="mt-3 text-2xl font-semibold leading-tight sm:text-3xl">
                        Example rooms across every state and union territory.
                      </h2>
                      <p className="mt-3 text-sm font-medium leading-6 text-muted-foreground">
                        The landing map now shows sample civic issues across
                        India. Real approved rooms will replace these previews
                        as requests move through moderation.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div className="animate-appear-zoom absolute inset-x-0 bottom-0 -z-10 mx-auto h-48 max-w-3xl rounded-full bg-brand-foreground/40 blur-3xl opacity-0 delay-1000" />
          </div>
        </div>
      </div>
    </Section>
  );
}
