"use client";

import { Moon, Shuffle, Sun, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { cn } from "@/lib/utils";

import { Button } from "./button";

const brandThemes = [
  {
    id: "deep-teal",
    label: "Deep teal",
    color: "#115E59",
  },
  {
    id: "red",
    label: "Red",
    color: "oklch(63.7% 0.237 25.331)",
  },
  {
    id: "violet",
    label: "Violet",
    color: "oklch(62.7% 0.265 303.9)",
  },
  {
    id: "zinc",
    label: "Zinc",
    color: "oklch(55.2% 0.016 285.938)",
  },
  {
    id: "sky",
    label: "Sky",
    color: "oklch(68.5% 0.169 237.323)",
  },
  {
    id: "purple",
    label: "Purple gold",
    color: "linear-gradient(135deg, oklch(62.7% 0.265 303.9), oklch(82.8% 0.189 84.429))",
  },
  {
    id: "emerald",
    label: "Emerald",
    color: "oklch(69.6% 0.17 162.48)",
  },
  {
    id: "cyan",
    label: "Cyan",
    color: "oklch(71.5% 0.143 215.221)",
  },
] as const;

const radiusOptions = [
  { id: "none", label: "Sharp", previewRadius: "0rem" },
  { id: "sm", label: "Small radius", previewRadius: "0.25rem" },
  { id: "md", label: "Medium radius", previewRadius: "0.5rem" },
  { id: "lg", label: "Large radius", previewRadius: "999px" },
] as const;

type BrandTheme = (typeof brandThemes)[number]["id"];
type RadiusTheme = (typeof radiusOptions)[number]["id"];
type Mode = "light" | "dark";

function isBrandTheme(value: string | null): value is BrandTheme {
  return brandThemes.some((theme) => theme.id === value);
}

function isRadiusTheme(value: string | null): value is RadiusTheme {
  return radiusOptions.some((option) => option.id === value);
}

function isMode(value: string | null): value is Mode {
  return value === "light" || value === "dark";
}

function getSavedBrand() {
  if (typeof window === "undefined") return "deep-teal";
  const savedBrand = window.localStorage.getItem("crox-brand-theme");
  return isBrandTheme(savedBrand) ? savedBrand : "deep-teal";
}

function getSavedRadius() {
  if (typeof window === "undefined") return "md";
  const savedRadius = window.localStorage.getItem("crox-radius-theme");
  return isRadiusTheme(savedRadius) ? savedRadius : "md";
}

function getSavedMode() {
  if (typeof window === "undefined") return "dark";
  const savedMode = window.localStorage.getItem("crox-mode-theme");
  return isMode(savedMode) ? savedMode : "dark";
}

export function ThemeCustomizer({
  isOpen,
  onClose,
}: {
  isOpen: boolean;
  onClose: () => void;
}) {
  const [brand, setBrand] = useState<BrandTheme>(getSavedBrand);
  const [radius, setRadius] = useState<RadiusTheme>(getSavedRadius);
  const [mode, setMode] = useState<Mode>(getSavedMode);

  const randomTargets = useMemo(
    () => ({
      brands: brandThemes.map((theme) => theme.id),
      radii: radiusOptions.map((option) => option.id),
    }),
    [],
  );

  useEffect(() => {
    const root = document.documentElement;
    root.dataset.brand = brand;
    root.dataset.radius = radius;
    root.classList.toggle("dark", mode === "dark");
    root.style.colorScheme = mode;
    window.localStorage.setItem("crox-brand-theme", brand);
    window.localStorage.setItem("crox-radius-theme", radius);
    window.localStorage.setItem("crox-mode-theme", mode);
  }, [brand, mode, radius]);

  function shuffleTheme() {
    const nextBrand =
      randomTargets.brands[Math.floor(Math.random() * randomTargets.brands.length)];
    const nextRadius =
      randomTargets.radii[Math.floor(Math.random() * randomTargets.radii.length)];
    const nextMode = Math.random() > 0.5 ? "dark" : "light";

    setBrand(nextBrand);
    setRadius(nextRadius);
    setMode(nextMode);
  }

  return (
    <div className="fixed inset-x-0 bottom-4 z-[60] flex justify-center px-3">
      {isOpen ? (
        <div className="flex max-w-[calc(100vw-1.5rem)] items-center gap-2 overflow-x-auto rounded-2xl bg-background/85 p-2 shadow-2xl ring-1 ring-border/35 backdrop-blur-xl dark:ring-white/10">
          <div className="flex items-center gap-1 rounded-xl bg-muted/70 p-1">
            {brandThemes.map((theme) => (
              <button
                key={theme.id}
                type="button"
                aria-label={`Use ${theme.label} theme`}
                title={theme.label}
                onClick={() => setBrand(theme.id)}
                className={cn(
                  "flex size-9 shrink-0 items-center justify-center rounded-xl border border-transparent transition",
                  brand === theme.id &&
                    "border-border/50 bg-background shadow-md dark:border-white/10",
                )}
              >
                <span
                  className="size-5 rounded-full shadow-sm"
                  style={{ background: theme.color }}
                />
              </button>
            ))}
          </div>

          <div className="h-8 w-px shrink-0 bg-border/35 dark:bg-white/10" />

          <div className="flex items-center gap-1 rounded-xl bg-muted/70 p-1">
            {radiusOptions.map((option) => (
              <button
                key={option.id}
                type="button"
                aria-label={`Use ${option.label}`}
                title={option.label}
                onClick={() => setRadius(option.id)}
                className={cn(
                  "flex size-9 shrink-0 items-center justify-center rounded-lg border border-transparent transition",
                  radius === option.id &&
                    "border-border/50 bg-background shadow-md dark:border-white/10",
                )}
              >
                <span
                  className="block size-5 border-2 border-foreground/75"
                  style={{ borderRadius: option.previewRadius }}
                />
              </button>
            ))}
          </div>

          <div className="h-8 w-px shrink-0 bg-border/35 dark:bg-white/10" />

          <div className="flex items-center gap-1 rounded-xl bg-muted/70 p-1">
            <button
              type="button"
              aria-label="Use light mode"
              title="Light mode"
              onClick={() => setMode("light")}
              className={cn(
                "flex size-9 shrink-0 items-center justify-center rounded-lg border border-transparent transition",
                mode === "light" &&
                  "border-border/50 bg-background shadow-md dark:border-white/10",
              )}
            >
              <Sun className="size-4" aria-hidden="true" />
            </button>
            <button
              type="button"
              aria-label="Use dark mode"
              title="Dark mode"
              onClick={() => setMode("dark")}
              className={cn(
                "flex size-9 shrink-0 items-center justify-center rounded-lg border border-transparent transition",
                mode === "dark" &&
                  "border-border/50 bg-background shadow-md dark:border-white/10",
              )}
            >
              <Moon className="size-4" aria-hidden="true" />
            </button>
          </div>

          <Button size="sm" onClick={shuffleTheme} className="h-11 shrink-0 px-4">
            <Shuffle className="size-4" aria-hidden="true" />
            Shuffle
          </Button>

          <button
            type="button"
            aria-label="Close theme card"
            title="Close"
            onClick={onClose}
            className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-muted/70 text-muted-foreground transition hover:bg-muted hover:text-foreground"
          >
            <X className="size-4" aria-hidden="true" />
          </button>
        </div>
      ) : null}
    </div>
  );
}
