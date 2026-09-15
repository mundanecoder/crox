"use client";

import { Icon } from "@iconify/react";
import Link from "next/link";

import {
  FeedClipViewerModal,
  useClipQueryParam,
} from "@/components/app/feed-clips-carousel";
import { Button } from "@/components/ui/button";
import type { IssueVideoUpdate } from "@/lib/crox-video-updates";

export function IssueRoomClips({
  issueSlug,
  clips,
}: {
  issueSlug: string;
  clips: IssueVideoUpdate[];
}) {
  const {
    selectedClipIndex,
    openClip,
    closeClip,
    syncActiveClip,
  } = useClipQueryParam(clips);

  return (
    <>
      <div className="mb-4 flex items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
            Clips
          </p>
          <h2 className="mt-1 text-base font-bold">
            Videos uploaded for this room.
          </h2>
        </div>
        <Button size="sm" variant="secondary" className="rounded-lg" asChild>
          <Link href={`/video-updates?issue=${issueSlug}`}>
            <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
            Create
          </Link>
        </Button>
      </div>

      {!clips.length ? (
        <div className="rounded-xl bg-muted/20 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          No videos have been uploaded for this room yet.
        </div>
      ) : (
        <div className="-mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto px-4 pb-2 sm:-mx-6 sm:px-6 [scrollbar-width:thin] [scrollbar-color:color-mix(in_oklch,var(--brand)_55%,transparent)_transparent]">
          {clips.map((clip, index) => (
            <article
              key={clip.id}
              className="group w-40 shrink-0 snap-start overflow-hidden rounded-xl bg-black ring-1 ring-white/10 transition hover:-translate-y-0.5 hover:ring-brand/35 sm:w-48"
            >
              <button
                type="button"
                onClick={() => openClip(index)}
                className="relative block aspect-[9/16] w-full cursor-pointer text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                aria-label={`Open clip ${clip.title}`}
              >
                {clip.video_url ? (
                  <video
                    src={clip.video_url}
                    muted
                    playsInline
                    preload="metadata"
                    className="h-full w-full bg-black object-cover transition duration-500 group-hover:scale-[1.025]"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center px-4 text-center text-xs font-semibold text-white/70">
                    Video unavailable
                  </div>
                )}
                <span className="absolute right-2 top-2 flex size-8 items-center justify-center rounded-full bg-white/18 text-white backdrop-blur-md transition group-hover:bg-brand">
                  <Icon
                    icon="material-symbols:play-arrow-rounded"
                    className="size-5"
                    aria-hidden="true"
                  />
                </span>
                <span className="absolute left-2 top-2 rounded-full bg-white/16 px-2 py-1 text-[9px] font-black uppercase tracking-[0.12em] text-white backdrop-blur-md">
                  {clip.issue_topic}
                </span>
                <span className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black via-black/60 to-transparent p-3 text-white">
                  <span className="line-clamp-2 text-sm font-black leading-4">
                    {clip.title}
                  </span>
                  {clip.caption ? (
                    <span className="mt-1 block line-clamp-1 text-[11px] font-semibold text-white/70">
                      {clip.caption}
                    </span>
                  ) : null}
                </span>
              </button>
            </article>
          ))}
        </div>
      )}

      {selectedClipIndex !== null ? (
        <FeedClipViewerModal
          clips={clips}
          initialIndex={selectedClipIndex}
          onActiveClipChange={syncActiveClip}
          onClose={closeClip}
        />
      ) : null}
    </>
  );
}
