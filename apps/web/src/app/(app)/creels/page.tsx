import { Icon } from "@iconify/react";
import Link from "next/link";

import { ClipsRouteViewer } from "@/components/app/clips-route-viewer";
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

      <main className="snap-y snap-mandatory overflow-y-auto bg-black px-0 pb-[calc(env(safe-area-inset-bottom)+5rem)] md:bg-background md:px-4 md:py-5 md:pb-24">
        {videoUpdates.length === 0 ? (
          <section className="m-4 rounded-xl border border-border/30 bg-muted/10 p-6 text-center dark:border-white/8">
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
        ) : (
          <ClipsRouteViewer clips={videoUpdates} />
        )}
      </main>
    </>
  );
}
