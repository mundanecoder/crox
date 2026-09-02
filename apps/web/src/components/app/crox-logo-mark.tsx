import { cn } from "@/lib/utils";

export function CroxLogoMark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "flex size-8 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-brand text-primary-foreground shadow-md shadow-brand/15",
        className,
      )}
      aria-hidden="true"
    >
      <svg
        viewBox="0 0 32 32"
        className="size-full"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <rect width="32" height="32" rx="9" fill="currentColor" opacity="0.16" />
        <path
          d="M16 6.5 23.5 9v6.3c0 5.1-2.9 8.8-7.5 10.2-4.6-1.4-7.5-5.1-7.5-10.2V9L16 6.5Z"
          fill="currentColor"
        />
        <path
          d="M12.4 16c0-2.5 1.7-4.2 4.2-4.2 1.2 0 2.2.3 3 .9l-1.2 1.9c-.5-.4-1.1-.6-1.8-.6-1.2 0-2 .8-2 2s.8 2 2 2c.7 0 1.3-.2 1.8-.6l1.2 1.9c-.8.7-1.8 1-3 1-2.5 0-4.2-1.8-4.2-4.3Z"
          fill="hsl(var(--background))"
        />
      </svg>
    </span>
  );
}
