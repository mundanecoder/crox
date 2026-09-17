"use client";

import { Icon } from "@iconify/react";
import { useState } from "react";

import { cn } from "@/lib/utils";

type OptionInfo = {
  value: string;
  label: string;
  hint: string;
};

export function OptionInfoModalButton({
  activeValue,
  label = "Explain room types",
  options,
}: {
  activeValue?: string;
  label?: string;
  options: OptionInfo[];
}) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        className="inline-flex size-8 cursor-pointer items-center justify-center rounded-lg bg-background text-muted-foreground ring-1 ring-border/30 transition hover:text-brand hover:ring-brand/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
        aria-label={label}
        title={label}
      >
        <Icon
          icon="material-symbols:info-outline-rounded"
          className="size-4"
          aria-hidden="true"
        />
      </button>

      {isOpen ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-background/78 p-4 backdrop-blur-xl"
          role="dialog"
          aria-modal="true"
          aria-label={label}
        >
          <div className="w-full max-w-2xl overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
            <div className="flex items-start justify-between gap-4 border-b border-border/25 px-5 py-4 dark:border-white/8">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
                  Room types
                </p>
                <h2 className="mt-1 text-lg font-bold">
                  Choose the right room format.
                </h2>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">
                  Pick the format that best matches what people need to do inside
                  the room.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="inline-flex size-9 cursor-pointer items-center justify-center rounded-lg text-muted-foreground ring-1 ring-border/25 transition hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                aria-label="Close room type explanation"
              >
                <Icon icon="material-symbols:close-rounded" className="size-5" />
              </button>
            </div>

            <div className="max-h-[70vh] overflow-y-auto p-4">
              <div className="grid gap-2 sm:grid-cols-2">
                {options.map((option) => {
                  const isActive = option.value === activeValue;
                  return (
                    <div
                      key={option.value}
                      className={cn(
                        "rounded-lg p-3 ring-1",
                        isActive
                          ? "bg-brand/10 ring-brand/30"
                          : "bg-muted/18 ring-border/20 dark:ring-white/8",
                      )}
                    >
                      <div className="flex items-center gap-2">
                        <span
                          className={cn(
                            "inline-flex size-7 items-center justify-center rounded-lg",
                            isActive
                              ? "bg-brand text-primary-foreground"
                              : "bg-background text-muted-foreground",
                          )}
                        >
                          <Icon
                            icon="material-symbols:info-outline-rounded"
                            className="size-4"
                            aria-hidden="true"
                          />
                        </span>
                        <h3 className="text-sm font-bold">{option.label}</h3>
                      </div>
                      <p className="mt-2 text-xs leading-5 text-muted-foreground">
                        {option.hint}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
