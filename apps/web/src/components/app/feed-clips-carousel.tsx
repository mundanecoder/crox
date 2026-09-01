"use client";

import { Icon } from "@iconify/react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { WheelEvent } from "react";

import type { IssueVideoUpdate } from "@/lib/crox-video-updates";

export function FeedClipsCarousel({
  videoUpdates,
}: {
  videoUpdates: IssueVideoUpdate[];
}) {
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const [selectedClipIndex, setSelectedClipIndex] = useState<number | null>(null);

  function scrollByCard(direction: "previous" | "next") {
    const scroller = scrollerRef.current;
    if (!scroller) return;

    const cardWidth = 172;
    scroller.scrollBy({
      left: direction === "next" ? cardWidth * 2 : -cardWidth * 2,
      behavior: "smooth",
    });
  }

  return (
    <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm font-bold">
          <Icon
            icon="material-symbols:movie-rounded"
            className="size-4 text-brand"
            aria-hidden="true"
          />
          Clips
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => scrollByCard("previous")}
            className="inline-flex size-7 items-center justify-center rounded-full bg-muted/25 text-muted-foreground ring-1 ring-border/25 transition hover:bg-muted/40 hover:text-foreground dark:ring-white/10"
            aria-label="Previous clips"
          >
            <Icon
              icon="material-symbols:chevron-left-rounded"
              className="size-5"
              aria-hidden="true"
            />
          </button>
          <button
            type="button"
            onClick={() => scrollByCard("next")}
            className="inline-flex size-7 items-center justify-center rounded-full bg-muted/25 text-muted-foreground ring-1 ring-border/25 transition hover:bg-muted/40 hover:text-foreground dark:ring-white/10"
            aria-label="Next clips"
          >
            <Icon
              icon="material-symbols:chevron-right-rounded"
              className="size-5"
              aria-hidden="true"
            />
          </button>
          <Link
            href="/creels"
            className="ml-1 text-xs font-bold text-muted-foreground transition hover:text-brand"
          >
            View all
          </Link>
        </div>
      </div>

      {videoUpdates.length === 0 ? (
        <div className="rounded-xl bg-muted/15 px-4 py-3 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          Issue-linked videos appear here after users publish them.
        </div>
      ) : (
        <div
          ref={scrollerRef}
          className="-mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto scroll-smooth px-4 pb-2 pr-12 [scrollbar-width:thin] [scrollbar-color:color-mix(in_oklch,var(--brand)_55%,transparent)_transparent]"
        >
          {videoUpdates.map((update, index) => (
            <article
              key={`video-reel-${update.id}`}
              className="group w-40 shrink-0 snap-start overflow-hidden rounded-2xl bg-black shadow-lg shadow-black/15 ring-1 ring-white/10 transition hover:-translate-y-0.5 hover:ring-brand/35"
            >
              <div className="relative aspect-[9/16] bg-muted/30">
                <button
                  type="button"
                  onClick={() => setSelectedClipIndex(index)}
                  className="block h-full w-full cursor-pointer text-left"
                  aria-label={`Open clip ${update.title}`}
                >
                  {update.video_url ? (
                    <video
                      src={update.video_url}
                      muted
                      playsInline
                      preload="metadata"
                      className="h-full w-full bg-black object-cover transition duration-500 group-hover:scale-[1.03]"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center px-4 text-center text-xs font-semibold text-white/70">
                      Video unavailable
                    </div>
                  )}
                </button>

                <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black via-black/25 to-black/10" />

                <div className="pointer-events-none absolute left-2.5 top-2.5 rounded-full bg-black/45 px-2 py-1 text-[9px] font-black uppercase tracking-[0.12em] text-white backdrop-blur">
                  {update.issue_topic}
                </div>

                <span className="pointer-events-none absolute right-2.5 top-2.5 flex size-8 items-center justify-center rounded-full bg-white/18 text-white shadow-lg shadow-black/20 backdrop-blur transition group-hover:bg-brand">
                  <Icon
                    icon="material-symbols:play-arrow-rounded"
                    className="size-5"
                    aria-hidden="true"
                  />
                </span>

                <div className="pointer-events-none absolute inset-x-0 bottom-0 p-3 text-white">
                  <h2 className="line-clamp-2 text-sm font-black leading-4">
                    {update.title}
                  </h2>
                  <p className="mt-1 line-clamp-1 text-[11px] font-semibold text-white/70">
                    {update.issue_location}
                  </p>
                  <Link
                    href={`/issues/${update.issue_slug}`}
                    className="pointer-events-auto mt-2 inline-flex size-7 items-center justify-center rounded-full bg-brand text-primary-foreground transition hover:bg-brand/90"
                    aria-label={`Open room for ${update.issue_title}`}
                    title="Open room"
                  >
                    <Icon
                      icon="material-symbols:forum-rounded"
                      className="size-3.5"
                      aria-hidden="true"
                    />
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {selectedClipIndex !== null ? (
        <FeedClipViewerModal
          clips={videoUpdates}
          initialIndex={selectedClipIndex}
          onClose={() => setSelectedClipIndex(null)}
        />
      ) : null}
    </section>
  );
}

function FeedClipViewerModal({
  clips,
  initialIndex,
  onClose,
}: {
  clips: IssueVideoUpdate[];
  initialIndex: number;
  onClose: () => void;
}) {
  const [activeIndex, setActiveIndex] = useState(initialIndex);
  const wheelLockRef = useRef(0);
  const activeClip = clips[activeIndex];
  const canGoPrevious = activeIndex > 0;
  const canGoNext = activeIndex < clips.length - 1;

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, []);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
        return;
      }

      if (event.key === "ArrowDown") {
        setActiveIndex((current) => Math.min(current + 1, clips.length - 1));
      }

      if (event.key === "ArrowUp") {
        setActiveIndex((current) => Math.max(current - 1, 0));
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [clips.length, onClose]);

  function handleWheel(event: WheelEvent<HTMLDivElement>) {
    const now = Date.now();
    if (now - wheelLockRef.current < 420 || Math.abs(event.deltaY) < 28) return;

    wheelLockRef.current = now;
    setActiveIndex((current) =>
      event.deltaY > 0
        ? Math.min(current + 1, clips.length - 1)
        : Math.max(current - 1, 0),
    );
  }

  async function shareClip() {
    const url = `${window.location.origin}/issues/${activeClip.issue_slug}#clips`;
    if (navigator.share) {
      await navigator.share({ title: activeClip.title, url });
      return;
    }
    await navigator.clipboard.writeText(url);
  }

  if (!activeClip) return null;

  return (
    <div
      className="fixed inset-0 z-[1200] bg-black/90 text-white backdrop-blur-xl"
      onWheel={handleWheel}
      role="dialog"
      aria-modal="true"
      aria-label="Clip viewer"
    >
      <button
        type="button"
        onClick={onClose}
        className="absolute right-4 top-4 z-20 inline-flex size-10 items-center justify-center rounded-full bg-white/10 text-white ring-1 ring-white/15 transition hover:bg-white/18"
        aria-label="Close clip viewer"
      >
        <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
      </button>

      <div className="flex h-full items-center justify-center gap-5 px-4 py-8 sm:px-6">
        <div className="hidden flex-col gap-2 md:flex">
          <button
            type="button"
            onClick={() => setActiveIndex((current) => Math.max(current - 1, 0))}
            disabled={!canGoPrevious}
            className="inline-flex size-10 items-center justify-center rounded-full bg-white/10 text-white ring-1 ring-white/15 transition hover:bg-white/18 disabled:cursor-not-allowed disabled:opacity-35"
            aria-label="Previous clip"
          >
            <Icon
              icon="material-symbols:keyboard-arrow-up-rounded"
              className="size-6"
              aria-hidden="true"
            />
          </button>
          <button
            type="button"
            onClick={() => setActiveIndex((current) => Math.min(current + 1, clips.length - 1))}
            disabled={!canGoNext}
            className="inline-flex size-10 items-center justify-center rounded-full bg-white/10 text-white ring-1 ring-white/15 transition hover:bg-white/18 disabled:cursor-not-allowed disabled:opacity-35"
            aria-label="Next clip"
          >
            <Icon
              icon="material-symbols:keyboard-arrow-down-rounded"
              className="size-6"
              aria-hidden="true"
            />
          </button>
        </div>

        <div className="relative flex h-[min(86vh,46rem)] w-full max-w-[min(86vw,26rem)] items-center justify-center">
          <div className="relative h-full w-full overflow-hidden rounded-[1.35rem] bg-black shadow-2xl shadow-black ring-1 ring-white/12">
            {activeClip.video_url ? (
              <video
                key={activeClip.id}
                src={activeClip.video_url}
                controls
                autoPlay
                muted
                playsInline
                preload="metadata"
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="flex h-full items-center justify-center px-6 text-center text-sm font-semibold text-white/70">
                Video unavailable
              </div>
            )}

            <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black via-black/45 to-transparent p-4">
              <p className="text-[10px] font-black uppercase tracking-[0.16em] text-brand">
                {activeClip.issue_topic}
              </p>
              <h2 className="mt-2 font-serif text-xl font-semibold leading-6">
                {activeClip.title}
              </h2>
              <p className="mt-1 line-clamp-2 text-sm font-medium text-white/72">
                {activeClip.caption}
              </p>
              <Link
                href={`/issues/${activeClip.issue_slug}`}
                className="pointer-events-auto mt-3 inline-flex h-8 items-center gap-1.5 rounded-full bg-brand px-3 text-xs font-black text-primary-foreground transition hover:bg-brand/90"
              >
                <Icon
                  icon="material-symbols:forum-rounded"
                  className="size-3.5"
                  aria-hidden="true"
                />
                Open room
              </Link>
            </div>
          </div>
        </div>

        <div className="flex flex-col items-center gap-3">
          <ClipViewerAction icon="material-symbols:favorite-outline-rounded" label="Like" />
          <Link
            href={`/issues/${activeClip.issue_slug}#discussion`}
            className="flex flex-col items-center gap-1 text-[11px] font-bold text-white/82 transition hover:text-white"
            title="Comment"
          >
            <span className="inline-flex size-11 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/15">
              <Icon icon="material-symbols:chat-bubble-outline-rounded" className="size-5" aria-hidden="true" />
            </span>
            Comment
          </Link>
          <ClipViewerAction
            icon="material-symbols:ios-share-rounded"
            label="Share"
            onClick={() => void shareClip()}
          />
          <ClipViewerAction icon="material-symbols:flag-outline-rounded" label="Report" danger />
          <Link
            href={`/profiles/${activeClip.creator_handle ?? activeClip.creator_user_id}`}
            className="mt-1 size-9 overflow-hidden rounded-full bg-white/10 ring-2 ring-brand/70 transition hover:ring-white"
            title={activeClip.creator_display_name}
          >
            {activeClip.creator_avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element -- Clerk avatar URLs are remote user media.
              <img
                src={activeClip.creator_avatar_url}
                alt=""
                className="h-full w-full object-cover"
              />
            ) : (
              <span className="flex h-full w-full items-center justify-center text-xs font-black">
                {activeClip.creator_display_name.slice(0, 1).toUpperCase()}
              </span>
            )}
          </Link>
        </div>
      </div>
    </div>
  );
}

function ClipViewerAction({
  icon,
  label,
  onClick,
  danger = false,
}: {
  icon: string;
  label: string;
  onClick?: () => void;
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={
        danger
          ? "flex flex-col items-center gap-1 text-[11px] font-bold text-red-300 transition hover:text-red-200"
          : "flex flex-col items-center gap-1 text-[11px] font-bold text-white/82 transition hover:text-white"
      }
      title={label}
    >
      <span className="inline-flex size-11 items-center justify-center rounded-full bg-white/10 ring-1 ring-white/15">
        <Icon icon={icon} className="size-5" aria-hidden="true" />
      </span>
      {label}
    </button>
  );
}
