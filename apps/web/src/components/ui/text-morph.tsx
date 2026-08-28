"use client";

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useMemo, useState } from "react";

import { cn } from "@/lib/utils";

type TextMorphProps = {
  words?: string[];
  interval?: number;
  loop?: boolean;
  onComplete?: () => void;
  className?: string;
};

const defaultWords = ["Education", "Waterlogging", "Corruption", "Public funds"];

export function TextMorph({
  words = defaultWords,
  interval = 420,
  loop = true,
  onComplete,
  className,
}: TextMorphProps) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (!words.length) return;

    const timer = window.setInterval(() => {
      setIndex((prev) => {
        if (loop) return (prev + 1) % words.length;
        if (prev === words.length - 1) {
          window.clearInterval(timer);
          return prev;
        }

        return Math.min(prev + 1, words.length - 1);
      });
    }, interval);

    return () => window.clearInterval(timer);
  }, [words, interval, loop]);

  useEffect(() => {
    if (loop || !words.length || index !== words.length - 1) return;

    const timer = window.setTimeout(() => {
      onComplete?.();
    }, interval);

    return () => window.clearTimeout(timer);
  }, [index, interval, loop, onComplete, words.length]);

  const chars = useMemo(() => Array.from(words[index] ?? ""), [index, words]);

  if (!words.length) return null;

  return (
    <AnimatePresence mode="popLayout">
      <motion.span
        key={index}
        className={cn("inline-flex overflow-hidden", className)}
        initial={{ opacity: 0, y: 5 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -5 }}
        transition={{ duration: 0.26 }}
      >
        {chars.map((char, i) => (
          <motion.span
            key={`${char}-${i}`}
            className="inline-block"
            initial={{ opacity: 0, y: 5, filter: "blur(5px)" }}
            animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
            exit={{ opacity: 0, y: -5, filter: "blur(5px)" }}
            transition={{
              delay: i * 0.018,
              duration: 0.2,
            }}
          >
            {char === " " ? "\u00A0" : char}
          </motion.span>
        ))}
      </motion.span>
    </AnimatePresence>
  );
}
