"use client";

import { EllipsisVertical, Menu, Palette, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { siteConfig } from "@/config/site";

import { Button } from "../../ui/button";

export default function Navbar({
  onChangeTheme,
}: {
  onChangeTheme?: () => void;
}) {
  const [isOptionsOpen, setIsOptionsOpen] = useState(false);

  function openThemeCustomizer() {
    onChangeTheme?.();
    setIsOptionsOpen(false);
  }

  return (
    <header className="sticky top-0 z-50 -mb-4 px-4 pb-4">
      <div className="fade-bottom bg-background/15 absolute left-0 h-24 w-full backdrop-blur-lg" />
      <div className="relative mx-auto max-w-container">
        <nav className="flex h-16 items-center justify-between rounded-b-xl border-x border-b border-border/55 bg-background/82 px-4 shadow-md backdrop-blur-xl dark:border-white/10 dark:bg-background/86">
          <a href={siteConfig.url} className="flex items-center gap-2 text-xl font-bold text-foreground">
            <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground shadow-md">
              <ShieldCheck className="size-4" aria-hidden="true" />
            </span>
            {siteConfig.name}
          </a>

          <div className="hidden items-center gap-6 md:flex">
            {siteConfig.nav.map((item) => (
              <a
                key={item.href}
                href={item.href}
                className="text-sm font-medium text-foreground/65 transition-colors hover:text-foreground"
              >
                {item.text}
              </a>
            ))}
          </div>

          <div className="hidden items-center gap-3 sm:flex">
            <a href="#sign-in" className="text-sm font-medium text-foreground/85 hover:text-foreground">
              Sign in
            </a>
            <Button size="sm" className="h-10 px-4 text-xs" asChild>
              <a href={siteConfig.getStartedUrl}>Get Started</a>
            </Button>
            <div className="relative">
              <button
                type="button"
                aria-label="Open more options"
                title="More options"
                aria-expanded={isOptionsOpen}
                onClick={() => setIsOptionsOpen((value) => !value)}
                className="flex size-10 items-center justify-center rounded-lg text-foreground/70 ring-1 ring-border/35 transition hover:bg-muted/70 hover:text-foreground dark:ring-white/10"
              >
                <EllipsisVertical className="size-5" aria-hidden="true" />
              </button>

              {isOptionsOpen ? (
                <div className="absolute right-0 top-12 w-44 rounded-xl bg-background/95 p-1.5 shadow-2xl ring-1 ring-border/35 backdrop-blur-xl dark:ring-white/10">
                  <button
                    type="button"
                    onClick={openThemeCustomizer}
                    className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs font-semibold text-foreground transition hover:bg-muted/70"
                  >
                    <Palette className="size-4 text-brand" aria-hidden="true" />
                    Change theme
                  </button>
                </div>
              ) : null}
            </div>
          </div>

          <Button variant="ghost" size="sm" className="md:hidden" aria-label="Open menu">
            <Menu className="size-5" aria-hidden="true" />
          </Button>
        </nav>
      </div>
    </header>
  );
}
