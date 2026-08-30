import { cn } from "@/lib/utils";

export function Skeleton({
  className,
}: {
  className?: string;
}) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-lg bg-muted/35 ring-1 ring-border/10 dark:bg-white/7 dark:ring-white/8",
        className,
      )}
    />
  );
}
