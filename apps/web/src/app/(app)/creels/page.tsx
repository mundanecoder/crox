import { Icon } from "@iconify/react";
import Link from "next/link";

import { CreelActions } from "@/components/app/creel-actions";
import { Button } from "@/components/ui/button";
import { listVideoUpdates } from "@/lib/crox-video-updates";

export default async function CreelsPage() {
  const videoUpdates = await listVideoUpdates({ limit: 50 })
    .then((page) => page.items)
    .catch(() => []);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Clips
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Short issue videos.
            </h1>
          </div>
          <Button size="sm" className="rounded-lg bg-brand text-primary-foreground hover:bg-brand/90" asChild>
            <Link href="/video-updates">
              <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
              Create
            </Link>
          </Button>
        </div>
      </header>

      <main className="snap-y snap-mandatory space-y-5 overflow-y-auto px-4 py-5 pb-24">
        {videoUpdates.length === 0 ? (
          <section className="rounded-xl border border-border/30 bg-muted/10 p-6 text-center dark:border-white/8">
            <span className="mx-auto flex size-11 items-center justify-center rounded-xl bg-brand/10 text-brand">
              <Icon icon="material-symbols:movie-rounded" className="size-5" aria-hidden="true" />
            </span>
            <h2 className="mt-4 text-sm font-bold">No clips yet.</h2>
            <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-muted-foreground">
              Publish a vertical video from an approved issue room and it will appear here.
            </p>
            <Button className="mt-4 rounded-lg bg-brand text-primary-foreground hover:bg-brand/90" asChild>
              <Link href="/video-updates">
                <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
                Create video
              </Link>
            </Button>
          </section>
        ) : null}

        {videoUpdates.map((update) => (
          <article
            key={update.id}
            className="snap-start"
          >
            <div className="mx-auto flex min-h-[calc(100svh-10rem)] w-full max-w-[34rem] items-center justify-center">
              <div className="grid w-full grid-cols-[minmax(0,24rem)_4.75rem] items-end justify-center gap-3">
                <div className="relative overflow-hidden rounded-2xl bg-black shadow-2xl shadow-black/30 ring-1 ring-white/10">
                  <div className="aspect-[9/16]">
                    {update.video_url ? (
                      <video
                        src={update.video_url}
                        controls
                        playsInline
                        preload="metadata"
                        className="h-full w-full bg-black object-cover"
                      />
                    ) : (
                      <div className="flex h-full items-center justify-center text-sm font-semibold text-white/70">
                        Video unavailable
                      </div>
                    )}
                  </div>

                  <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black via-black/70 to-transparent px-4 pb-5 pt-24 text-white">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-white/15 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] backdrop-blur">
                        {update.issue_topic}
                      </span>
                      <span className="rounded-full bg-white/15 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] backdrop-blur">
                        {update.issue_location}
                      </span>
                    </div>
                    <h2 className="mt-3 line-clamp-2 font-serif text-2xl font-semibold leading-tight">
                      {update.title}
                    </h2>
                    {update.caption ? (
                      <p className="mt-2 line-clamp-2 text-sm leading-6 text-white/75">
                        {update.caption}
                      </p>
                    ) : null}
                  </div>

                  <div className="absolute inset-x-3 top-3">
                    <Link
                      href={`/issues/${update.issue_slug}`}
                      className="flex items-center gap-2 rounded-xl bg-black/45 px-3 py-2 text-white shadow-lg shadow-black/20 ring-1 ring-white/10 backdrop-blur transition hover:bg-brand"
                    >
                      <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-white/12">
                        <Icon icon="material-symbols:forum-rounded" className="size-4" aria-hidden="true" />
                      </span>
                      <span className="min-w-0">
                        <span className="block text-[10px] font-black uppercase tracking-[0.12em] text-white/60">
                          Open linked room
                        </span>
                        <span className="block truncate text-xs font-bold">
                          {update.issue_title}
                        </span>
                      </span>
                    </Link>
                  </div>
                </div>

                <div className="pb-3">
                  <CreelActions
                    videoUpdateId={update.id}
                    shareUrl={`/issues/${update.issue_slug}`}
                    commentsUrl={`/issues/${update.issue_slug}#discussion`}
                  />
                </div>
              </div>
            </div>
          </article>
        ))}
      </main>
    </>
  );
}
