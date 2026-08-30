"use client";

import { Info, X } from "lucide-react";
import { useState } from "react";

import { cn } from "@/lib/utils";

export function DiscussionInfoButton({ compact = false }: { compact?: boolean }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setIsOpen((current) => !current)}
        className={cn(
          "inline-flex items-center justify-center rounded-full text-muted-foreground transition hover:text-brand",
          compact
            ? "size-5 bg-transparent"
            : "size-8 bg-muted/35 ring-1 ring-border/20 dark:ring-white/8",
        )}
        aria-expanded={isOpen}
        aria-label="Discussion rules"
        title="Discussion rules"
      >
        {isOpen ? (
          <X className={compact ? "size-3" : "size-4"} aria-hidden="true" />
        ) : (
          <Info className={compact ? "size-3" : "size-4"} aria-hidden="true" />
        )}
      </button>

      {isOpen ? (
        <div className="absolute right-0 top-10 z-10 w-[min(20rem,calc(100vw-2rem))] rounded-xl bg-background p-3 text-left shadow-xl ring-1 ring-border/25 dark:ring-white/10">
          <p className="text-xs font-bold text-foreground">Comment responsibly</p>
          <p className="mt-1.5 text-xs leading-5 text-muted-foreground">
            Discussion uses user credit limits. Keep comments factual, accountable,
            and respectful. Abuse, spam, threats, or repeated false claims can lead
            to temporary suspension or account banning.
          </p>
        </div>
      ) : null}
    </div>
  );
}
