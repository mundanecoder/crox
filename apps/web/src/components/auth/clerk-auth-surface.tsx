"use client";

import type { ReactNode } from "react";
import Link from "next/link";

import { CroxLogoMark, CroxzWordmark } from "@/components/app/crox-logo-mark";

export const clerkCroxAppearance = {
  elements: {
    cardBox:
      "shadow-none border border-border/60 bg-background/95 rounded-2xl",
    card: "bg-transparent shadow-none",
    headerTitle: "font-serif text-2xl text-foreground",
    headerSubtitle: "text-muted-foreground",
    formButtonPrimary:
      "bg-brand text-primary-foreground hover:bg-brand/90 shadow-none",
    footerActionLink: "text-primary hover:text-primary/80",
    socialButtonsBlockButton:
      "border-border/70 bg-background hover:bg-muted/50 text-foreground",
  },
};

export function ClerkAuthSurface({
  eyebrow,
  title,
  description,
  children,
}: {
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <main className="relative isolate flex min-h-screen items-center justify-center overflow-hidden bg-background px-4 py-14 text-foreground">
      <div className="absolute inset-0 -z-10 bg-[radial-gradient(circle_at_50%_0%,color-mix(in_oklch,var(--primary)_18%,transparent),transparent_36%),linear-gradient(180deg,transparent,rgba(0,0,0,.34))]" />
      <div className="absolute inset-0 -z-10 opacity-[0.07] [background-image:linear-gradient(to_right,currentColor_1px,transparent_1px),linear-gradient(to_bottom,currentColor_1px,transparent_1px)] [background-size:42px_42px]" />

      <section className="grid w-full max-w-5xl gap-8 lg:grid-cols-[0.9fr_1fr] lg:items-center">
        <div className="space-y-6">
          <Link href="/" className="inline-flex items-center gap-2 text-xl font-bold">
            <CroxLogoMark className="size-9" />
            <CroxzWordmark className="text-xl" />
          </Link>
          <div className="space-y-3">
            <p className="text-xs font-bold uppercase tracking-[0.22em] text-primary">
              {eyebrow}
            </p>
            <h1 className="font-serif text-4xl font-bold leading-none text-balance sm:text-5xl">
              {title}
            </h1>
            <p className="max-w-xl text-sm leading-6 text-muted-foreground sm:text-base">
              {description}
            </p>
          </div>
        </div>

        <div className="flex justify-center lg:justify-end">{children}</div>
      </section>
    </main>
  );
}
