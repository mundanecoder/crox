import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";

export function AppPageSkeleton() {
  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <Skeleton className="h-3 w-24" />
        <Skeleton className="mt-3 h-8 w-56" />
        <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_10rem]">
          <Skeleton className="h-10" />
          <Skeleton className="h-10" />
        </div>
      </header>
      <section className="space-y-3 px-4 py-5 pb-24">
        <RoomCardSkeleton />
        <RoomCardSkeleton />
        <RoomCardSkeleton />
      </section>
    </>
  );
}

export function AccountGateSkeleton() {
  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto grid min-h-screen w-full max-w-[1360px] grid-cols-1 lg:grid-cols-[12.5rem_minmax(0,1fr)_17.5rem] 2xl:grid-cols-[13.5rem_minmax(0,44rem)_20rem]">
        <aside className="hidden border-r border-border/35 px-3 py-4 lg:block dark:border-white/8">
          <Skeleton className="mb-7 h-9 w-28" />
          <div className="space-y-2">
            {Array.from({ length: 6 }).map((_, index) => (
              <Skeleton key={index} className="h-10" />
            ))}
          </div>
        </aside>
        <section className="min-w-0 border-r border-border/35 dark:border-white/8">
          <AppPageSkeleton />
        </section>
        <aside className="hidden px-4 py-5 lg:block 2xl:px-5">
          <Skeleton className="ml-auto h-9 w-24" />
          <div className="mt-5 space-y-3">
            <Skeleton className="h-32" />
            <Skeleton className="h-28" />
            <Skeleton className="h-24" />
          </div>
        </aside>
      </div>
    </main>
  );
}

export function AccountGateError({ onRetry }: { onRetry: () => Promise<void> }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 text-foreground">
      <section className="w-full max-w-sm rounded-xl border border-border/50 bg-card p-5 text-center shadow-xl dark:border-white/10">
        <p className="text-sm font-semibold text-brand">Account check failed</p>
        <h1 className="mt-2 font-serif text-2xl font-semibold">
          We could not load your Croxz account.
        </h1>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">
          Refresh the account check before entering the app. This keeps new users
          on the onboarding flow.
        </p>
        <Button type="button" className="mt-5 w-full" onClick={() => void onRetry()}>
          Retry
        </Button>
      </section>
    </main>
  );
}

export function RoomCardSkeleton() {
  return (
    <div className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
      <div className="flex gap-3">
        <Skeleton className="size-10 rounded-full" />
        <div className="min-w-0 flex-1 space-y-3">
          <div className="flex gap-2">
            <Skeleton className="h-4 w-20" />
            <Skeleton className="h-4 w-16" />
            <Skeleton className="h-4 w-24" />
          </div>
          <Skeleton className="h-7 w-4/5" />
          <Skeleton className="h-4 w-1/2" />
          <div className="space-y-2">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
          </div>
          <div className="flex flex-wrap justify-between gap-3">
            <Skeleton className="h-5 w-52" />
            <Skeleton className="h-9 w-28" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function RequestDetailSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-40" />
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-3">
          <Skeleton className="h-24" />
          <Skeleton className="h-64" />
          <Skeleton className="h-40" />
        </div>
        <div className="space-y-3">
          <Skeleton className="h-48" />
          <Skeleton className="h-48" />
        </div>
      </div>
    </div>
  );
}

export function IssueRoomSkeleton() {
  return (
    <article className="w-full">
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8 sm:px-6">
        <Skeleton className="h-3 w-32" />
        <Skeleton className="mt-3 h-8 w-4/5 max-w-xl" />
        <Skeleton className="mt-3 h-4 w-72 max-w-full" />
        <Skeleton className="mt-2 h-4 w-56 max-w-full" />
      </header>

      <section className="border-b border-border/35 px-4 py-5 dark:border-white/8 sm:px-6">
        <Skeleton className="aspect-[16/8] w-full rounded-xl" />
        <div className="mt-4 space-y-2">
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-5/6" />
          <Skeleton className="h-4 w-2/3" />
        </div>
        <div className="mt-4 flex flex-wrap gap-3">
          <Skeleton className="h-5 w-24" />
          <Skeleton className="h-5 w-24" />
          <Skeleton className="h-5 w-24" />
          <Skeleton className="h-5 w-24" />
        </div>
      </section>

      <section className="grid gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-2 dark:border-white/8 sm:px-6">
        {Array.from({ length: 4 }).map((_, index) => (
          <div
            key={index}
            className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8"
          >
            <Skeleton className="h-4 w-32" />
            <div className="mt-4 space-y-2">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
            </div>
          </div>
        ))}
      </section>

      <section className="px-4 py-5 pb-24 sm:px-6">
        <Skeleton className="h-4 w-36" />
        <div className="mt-4 space-y-3">
          <Skeleton className="h-20 w-full rounded-xl" />
          <Skeleton className="h-20 w-full rounded-xl" />
        </div>
      </section>
    </article>
  );
}

export function IssueRoomRightRailSkeleton() {
  return (
    <div className="space-y-3">
      <Skeleton className="h-32 rounded-xl" />
      <Skeleton className="h-28 rounded-xl" />
      <Skeleton className="h-24 rounded-xl" />
    </div>
  );
}

export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="divide-y divide-border/20 dark:divide-white/8">
      {Array.from({ length: rows }).map((_, index) => (
        <div key={index} className="grid gap-3 px-4 py-3 md:grid-cols-[2fr_1fr_1fr]">
          <div className="space-y-2">
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-3 w-full" />
          </div>
          <Skeleton className="h-7 w-24" />
          <Skeleton className="h-8 w-20 md:justify-self-end" />
        </div>
      ))}
    </div>
  );
}

export function TableBodySkeleton({
  columns,
  rows = 5,
}: {
  columns: number;
  rows?: number;
}) {
  return (
    <>
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <tr key={rowIndex} className="bg-background/35">
          {Array.from({ length: columns }).map((__, columnIndex) => (
            <td key={columnIndex} className="px-3 py-3 first:px-4">
              <Skeleton
                className={
                  columnIndex === 0
                    ? "h-8 w-48 max-w-full"
                    : columnIndex === columns - 1
                      ? "ml-auto h-8 w-20"
                      : "h-5 w-24 max-w-full"
                }
              />
            </td>
          ))}
        </tr>
      ))}
    </>
  );
}
