"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { TextMorph } from "@/components/ui/text-morph";
import { cn } from "@/lib/utils";

const launchWords = [
  "Education system",
  "Waterlogging",
  "Political awareness",
  "Corruption",
  "Public funds",
  "Healthcare",
  "Jobs and exams",
  "Women safety",
  "Local governance",
  "Flood relief",
];

const reflectionLines = [
  "Aah...",
  "You know what...",
  "It is a never-ending list.",
  "Let us begin where it matters.",
  "Welcome to Croxz.",
];

const wordHighlightMs = 330;
const linePauseMs = 420;

export function CroxOnboardingLaunch() {
  const router = useRouter();
  const [phase, setPhase] = useState<"issues" | "reflection">("issues");
  const [activeLine, setActiveLine] = useState(0);
  const [activeWord, setActiveWord] = useState(0);

  useEffect(() => {
    if (phase !== "reflection") return;

    const timers: number[] = [];
    let elapsed = 0;

    reflectionLines.forEach((line, lineIndex) => {
      const words = line.split(/\s+/);

      timers.push(
        window.setTimeout(() => {
          setActiveLine(lineIndex);
          setActiveWord(0);
        }, elapsed),
      );

      words.forEach((_, wordIndex) => {
        if (wordIndex === 0) return;

        timers.push(
          window.setTimeout(() => {
            setActiveWord(wordIndex);
          }, elapsed + wordIndex * wordHighlightMs),
        );
      });

      elapsed += words.length * wordHighlightMs + linePauseMs;
    });

    timers.push(window.setTimeout(() => router.push("/feed"), elapsed + 700));

    return () => {
      timers.forEach(window.clearTimeout);
    };
  }, [phase, router]);

  return (
    <main className="relative isolate flex min-h-screen items-center justify-center overflow-hidden bg-background px-5 text-foreground">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <div className="absolute left-1/2 top-1/2 h-[34rem] w-[34rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand/10 blur-3xl" />
        <div className="absolute inset-0 opacity-[0.055] [background-image:linear-gradient(to_right,currentColor_1px,transparent_1px),linear-gradient(to_bottom,currentColor_1px,transparent_1px)] [background-size:48px_48px]" />
      </div>

      <section className="relative z-10 flex min-h-32 w-full max-w-4xl items-center justify-center text-center">
        {phase === "reflection" ? (
          <ReflectionCaption
            line={reflectionLines[activeLine]}
            activeWord={activeWord}
          />
        ) : (
          <TextMorph
            words={launchWords}
            interval={680}
            loop={false}
            onComplete={() => setPhase("reflection")}
            className="flex w-[min(90vw,42rem)] justify-center text-center font-serif text-[clamp(1.15rem,2.8vw,2.25rem)] font-semibold leading-none text-brand"
          />
        )}
      </section>
    </main>
  );
}

function ReflectionCaption({
  line,
  activeWord,
}: {
  line: string;
  activeWord: number;
}) {
  const words = line.split(/\s+/);

  return (
    <p className="flex w-[min(90vw,42rem)] flex-wrap items-center justify-center gap-x-2 gap-y-2 text-center font-serif text-[clamp(1.05rem,2.6vw,2rem)] font-semibold leading-tight text-balance">
      {words.map((word, index) => (
        <span
          key={`${word}-${index}`}
          className={cn(
            "inline-block transition duration-300",
            activeWord === index
              ? "scale-105 text-brand drop-shadow-[0_0_22px_color-mix(in_oklch,var(--brand)_35%,transparent)]"
              : "text-muted-foreground/48",
          )}
        >
          {word}
        </span>
      ))}
    </p>
  );
}
