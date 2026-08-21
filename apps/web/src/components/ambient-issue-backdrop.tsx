import type { CSSProperties } from "react";

type AmbientIssue = {
  label: string;
  top: string;
  left: string;
  rotate: string;
  delay: string;
  tone?: "brand";
};

type AmbientIssueStyle = CSSProperties & {
  "--ambient-rotate": string;
  "--ambient-drift-x": string;
  "--ambient-drift-y": string;
};

const ambientIssues: AmbientIssue[] = [
  { label: "Paper leak", top: "5%", left: "7%", rotate: "-8deg", delay: "-3s", tone: "brand" },
  { label: "Exam fraud", top: "9%", left: "68%", rotate: "5deg", delay: "-18s" },
  { label: "Fee scam", top: "14%", left: "18%", rotate: "4deg", delay: "-9s" },
  { label: "Seat blocking", top: "18%", left: "81%", rotate: "-6deg", delay: "-25s", tone: "brand" },
  { label: "Teacher shortage", top: "24%", left: "5%", rotate: "7deg", delay: "-14s" },
  { label: "School safety", top: "29%", left: "57%", rotate: "-4deg", delay: "-34s" },
  { label: "Fake degree", top: "35%", left: "78%", rotate: "8deg", delay: "-6s" },
  { label: "Scholarship delay", top: "40%", left: "13%", rotate: "-5deg", delay: "-29s", tone: "brand" },
  { label: "Result fraud", top: "46%", left: "64%", rotate: "3deg", delay: "-12s" },
  { label: "Coaching pressure", top: "52%", left: "25%", rotate: "6deg", delay: "-22s" },
  { label: "Hostel safety", top: "58%", left: "83%", rotate: "-8deg", delay: "-39s" },
  { label: "Ragging coverup", top: "64%", left: "8%", rotate: "4deg", delay: "-17s" },
  { label: "Bribe demand", top: "70%", left: "54%", rotate: "-5deg", delay: "-27s", tone: "brand" },
  { label: "Fund delay", top: "76%", left: "75%", rotate: "7deg", delay: "-8s" },
  { label: "Water crisis", top: "82%", left: "16%", rotate: "-6deg", delay: "-31s" },
  { label: "Hospital neglect", top: "88%", left: "61%", rotate: "5deg", delay: "-20s" },
  { label: "Broken roads", top: "93%", left: "36%", rotate: "-3deg", delay: "-36s" },
  { label: "Police inaction", top: "97%", left: "86%", rotate: "6deg", delay: "-11s", tone: "brand" },
] as const;

export function AmbientIssueBackdrop() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 z-0 overflow-hidden"
    >
      {ambientIssues.map((issue, index) => (
        <span
          key={issue.label}
          className={[
            "ambient-issue-chip absolute inline-flex whitespace-nowrap rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] backdrop-blur-[1px] sm:text-[11px]",
            issue.tone === "brand"
              ? "border-brand/16 bg-brand/6 text-brand/38 shadow-[0_0_28px_color-mix(in_oklch,var(--brand)_10%,transparent)]"
              : "border-foreground/8 bg-background/18 text-foreground/18 dark:text-foreground/20",
            index % 3 === 0 ? "hidden sm:inline-flex" : "",
          ].join(" ")}
          style={
            {
              top: issue.top,
              left: issue.left,
              "--ambient-rotate": issue.rotate,
              "--ambient-drift-x": index % 2 === 0 ? "18px" : "-16px",
              "--ambient-drift-y": index % 4 === 0 ? "-12px" : "10px",
              animationDelay: issue.delay,
            } as AmbientIssueStyle
          }
        >
          {issue.label}
        </span>
      ))}
    </div>
  );
}
