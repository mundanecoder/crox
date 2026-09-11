"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { CSSProperties } from "react";

import { CroxzWordmark } from "@/components/app/crox-logo-mark";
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
  "Welcome",
];

const issueWordIntervalMs = 440;
const wordHighlightMs = 240;
const linePauseMs = 280;
const brandRedirectDelayMs = 2400;
const reducedMotionRedirectDelayMs = 1400;

type LogoPart = {
  id: string;
  initialTransform: string;
  delayMs: number;
  path: string;
  circle: {
    cx: number;
    cy: number;
  };
};

const logoParts: LogoPart[] = [
  {
    id: "top",
    initialTransform: "translate3d(0, -7.5rem, 0) rotate(-10deg) scale(0.76)",
    delayMs: 80,
    path: "M365 285 L500 420 L635 285",
    circle: { cx: 500, cy: 135 },
  },
  {
    id: "left",
    initialTransform: "translate3d(-7.5rem, -1.25rem, 0) rotate(10deg) scale(0.76)",
    delayMs: 170,
    path: "M285 365 L420 500 L285 635",
    circle: { cx: 135, cy: 500 },
  },
  {
    id: "right",
    initialTransform: "translate3d(7.5rem, -1.25rem, 0) rotate(-10deg) scale(0.76)",
    delayMs: 170,
    path: "M715 365 L580 500 L715 635",
    circle: { cx: 865, cy: 500 },
  },
  {
    id: "bottom",
    initialTransform: "translate3d(0, 7.5rem, 0) rotate(10deg) scale(0.76)",
    delayMs: 260,
    path: "M365 715 L500 580 L635 715",
    circle: { cx: 500, cy: 865 },
  },
];

export function CroxOnboardingLaunch() {
  const router = useRouter();
  const [phase, setPhase] = useState<"issues" | "reflection" | "brand">("issues");
  const [activeLine, setActiveLine] = useState(0);
  const [activeWord, setActiveWord] = useState(0);
  const [isReducedMotion, setIsReducedMotion] = useState(false);
  const [isLogoAssembled, setIsLogoAssembled] = useState(false);
  const [isLogoSettled, setIsLogoSettled] = useState(false);
  const [showWordmark, setShowWordmark] = useState(false);

  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    setIsReducedMotion(reduceMotion);
  }, []);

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

    timers.push(window.setTimeout(() => setPhase("brand"), elapsed + 120));

    return () => {
      timers.forEach(window.clearTimeout);
    };
  }, [phase]);

  useEffect(() => {
    if (phase !== "brand") return;

    const timers: number[] = [];

    if (isReducedMotion) {
      setIsLogoAssembled(true);
      setIsLogoSettled(true);
      setShowWordmark(true);
      timers.push(
        window.setTimeout(() => router.replace("/feed"), reducedMotionRedirectDelayMs),
      );
    } else {
      const frame = window.requestAnimationFrame(() => setIsLogoAssembled(true));
      timers.push(window.setTimeout(() => setIsLogoSettled(true), 860));
      timers.push(window.setTimeout(() => setShowWordmark(true), 1060));
      timers.push(window.setTimeout(() => router.replace("/feed"), brandRedirectDelayMs));

      return () => {
        window.cancelAnimationFrame(frame);
        timers.forEach(window.clearTimeout);
      };
    }

    return () => {
      timers.forEach(window.clearTimeout);
    };
  }, [isReducedMotion, phase, router]);

  return (
    <main className="relative isolate flex min-h-screen items-center justify-center overflow-hidden bg-background px-5 text-foreground">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0">
        <div className="absolute left-1/2 top-1/2 h-[28rem] w-[28rem] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand/10 blur-3xl sm:h-[34rem] sm:w-[34rem]" />
        <div className="absolute inset-0 opacity-[0.055] [background-image:linear-gradient(to_right,currentColor_1px,transparent_1px),linear-gradient(to_bottom,currentColor_1px,transparent_1px)] [background-size:48px_48px]" />
      </div>

      <section className="relative z-10 flex min-h-80 w-full max-w-4xl flex-col items-center justify-center text-center">
        {phase === "brand" ? (
          <BrandResolveMoment
            isLogoAssembled={isLogoAssembled}
            isLogoSettled={isLogoSettled}
            isReducedMotion={isReducedMotion}
            showWordmark={showWordmark}
          />
        ) : phase === "reflection" ? (
          <ReflectionCaption
            line={reflectionLines[activeLine]}
            activeWord={activeWord}
          />
        ) : (
          <TextMorph
            words={launchWords}
            interval={issueWordIntervalMs}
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

function BrandResolveMoment({
  isLogoAssembled,
  isLogoSettled,
  isReducedMotion,
  showWordmark,
}: {
  isLogoAssembled: boolean;
  isLogoSettled: boolean;
  isReducedMotion: boolean;
  showWordmark: boolean;
}) {
  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative flex size-36 items-center justify-center sm:size-44">
        <div
          aria-hidden="true"
          className="absolute inset-3 rounded-full bg-brand/12 blur-2xl transition duration-700"
          style={{
            opacity: isLogoSettled ? 1 : 0,
            transform: isLogoSettled ? "scale(1.04)" : "scale(0.62)",
          }}
        />
        <span
          aria-hidden="true"
          className="absolute size-[72%] rounded-full border border-brand/20 transition duration-700"
          style={{
            opacity: isLogoSettled ? 0 : 1,
            transform: isLogoAssembled ? "scale(1.1)" : "scale(0.55)",
          }}
        />
        <CroxzLaunchLogo
          isAssembled={isLogoAssembled}
          isLogoSettled={isLogoSettled}
          isReducedMotion={isReducedMotion}
        />
      </div>

      <div
        className="mt-5 transition duration-500 ease-out"
        style={{
          opacity: showWordmark ? 1 : 0,
          transform: showWordmark
            ? "translate3d(0, 0, 0)"
            : "translate3d(0, 0.55rem, 0)",
        }}
      >
        <CroxzWordmark className="font-serif text-4xl font-semibold tracking-normal sm:text-5xl" />
      </div>
    </div>
  );
}

function CroxzLaunchLogo({
  isAssembled,
  isLogoSettled,
  isReducedMotion,
}: {
  isAssembled: boolean;
  isLogoSettled: boolean;
  isReducedMotion: boolean;
}) {
  return (
    <svg
      aria-label="Croxz logo assembling"
      role="img"
      viewBox="0 0 1000 1000"
      className="relative size-full text-brand drop-shadow-[0_0_34px_color-mix(in_oklch,var(--brand)_34%,transparent)]"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      {logoParts.map((part) => (
        <g
          key={part.id}
          stroke="currentColor"
          strokeWidth="92"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={logoPartStyle(part, isAssembled, isLogoSettled, isReducedMotion)}
        >
          <path d={part.path} />
          <circle
            cx={part.circle.cx}
            cy={part.circle.cy}
            r="48"
            fill="currentColor"
            stroke="none"
          />
        </g>
      ))}
    </svg>
  );
}

function logoPartStyle(
  part: LogoPart,
  isAssembled: boolean,
  isLogoSettled: boolean,
  isReducedMotion: boolean,
): CSSProperties {
  if (isReducedMotion) {
    return {
      opacity: 1,
      transform: "translate3d(0, 0, 0) scale(1)",
      transformOrigin: "center",
    };
  }

  return {
    opacity: isAssembled ? 1 : 0,
    transform: isLogoSettled
      ? "translate3d(0, 0, 0) rotate(0deg) scale(1)"
      : isAssembled
        ? "translate3d(0, 0, 0) rotate(0deg) scale(1.08)"
      : part.initialTransform,
    transformOrigin: "center",
    transitionDelay: `${part.delayMs}ms`,
    transitionDuration: isLogoSettled ? "360ms" : "760ms",
    transitionProperty: "opacity, transform",
    transitionTimingFunction: "cubic-bezier(0.22, 1, 0.36, 1)",
    willChange: "opacity, transform",
  };
}
