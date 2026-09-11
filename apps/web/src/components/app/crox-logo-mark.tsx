import { cn } from "@/lib/utils";

export function CroxLogoMark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "flex size-8 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-brand/12 shadow-md shadow-brand/15 ring-1 ring-brand/20",
        className,
      )}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 1000 1000"
        className="size-[82%] text-brand"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <g stroke="currentColor" strokeWidth="92" strokeLinecap="round" strokeLinejoin="round">
          <path d="M365 285 L500 420 L635 285" />
          <circle cx="500" cy="135" r="48" fill="currentColor" stroke="none" />
        </g>
        <g stroke="currentColor" strokeWidth="92" strokeLinecap="round" strokeLinejoin="round">
          <path d="M285 365 L420 500 L285 635" />
          <circle cx="135" cy="500" r="48" fill="currentColor" stroke="none" />
        </g>
        <g stroke="currentColor" strokeWidth="92" strokeLinecap="round" strokeLinejoin="round">
          <path d="M715 365 L580 500 L715 635" />
          <circle cx="865" cy="500" r="48" fill="currentColor" stroke="none" />
        </g>
        <g stroke="currentColor" strokeWidth="92" strokeLinecap="round" strokeLinejoin="round">
          <path d="M365 715 L500 580 L635 715" />
          <circle cx="500" cy="865" r="48" fill="currentColor" stroke="none" />
        </g>
      </svg>
    </span>
  );
}

export function CroxzWordmark({ className }: { className?: string }) {
  return (
    <span className={cn("font-bold text-foreground", className)}>
      Crox<span className="text-brand">z</span>
    </span>
  );
}
