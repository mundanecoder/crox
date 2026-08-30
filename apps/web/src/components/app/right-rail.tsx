import { Icon } from "@iconify/react";
import Link from "next/link";

import { issueRooms } from "@/lib/crox-data";

export function RightRail() {
  return (
    <div className="space-y-3">
      <section className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/25 dark:ring-white/8">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[13px] font-semibold">Moderator queue</h2>
          <Icon icon="material-symbols:verified-user-rounded" className="size-4 shrink-0 text-brand" aria-hidden="true" />
        </div>
        <div className="space-y-2">
          {issueRooms.length === 0 ? (
            <div className="rounded-lg bg-background/64 p-2.5 text-[13px] leading-5 text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              No public rooms are waiting in this view.
            </div>
          ) : null}

          {issueRooms.slice(0, 3).map((issue) => (
            <Link
              key={issue.slug}
              href={`/issues/${issue.slug}`}
              className="block rounded-lg bg-background/64 p-2.5 text-[13px] ring-1 ring-border/20 transition hover:bg-background dark:ring-white/8"
            >
              <p className="font-semibold leading-5">{issue.title}</p>
              <p className="mt-1 text-xs text-muted-foreground">{issue.status} · {issue.scope}</p>
            </Link>
          ))}
        </div>
      </section>

      <section className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/25 dark:ring-white/8">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-[13px] font-semibold">Trending accountability</h2>
          <Icon icon="material-symbols:local-fire-department-rounded" className="size-4 shrink-0 text-brand" aria-hidden="true" />
        </div>
        <div className="space-y-2.5 text-[13px]">
          <div className="rounded-lg bg-background/64 p-2.5 leading-5 text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            Trending issues will appear after real room activity is available.
          </div>
        </div>
      </section>

      <section className="rounded-xl bg-brand/10 p-3 ring-1 ring-brand/15">
        <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-brand">
          <Icon icon="material-symbols:schedule-rounded" className="size-3.5 shrink-0" aria-hidden="true" />
          Live now
        </div>
        <h2 className="mt-2.5 text-sm font-semibold">No live discussions</h2>
        <p className="mt-1.5 text-[13px] leading-5 text-muted-foreground">
          Live discussions will show here when an approved issue room starts one.
        </p>
      </section>
    </div>
  );
}
