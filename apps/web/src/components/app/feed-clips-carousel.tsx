"use client";

import { Icon } from "@iconify/react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { VideoUpdateReportButton } from "@/components/app/video-update-report-button";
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

    scroller.scrollBy({
      left: direction === "next" ? 344 : -344,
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
            className="inline-flex size-7 cursor-pointer items-center justify-center rounded-full bg-muted/25 text-muted-foreground ring-1 ring-border/25 transition hover:bg-muted/40 hover:text-foreground dark:ring-white/10"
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
            className="inline-flex size-7 cursor-pointer items-center justify-center rounded-full bg-muted/25 text-muted-foreground ring-1 ring-border/25 transition hover:bg-muted/40 hover:text-foreground dark:ring-white/10"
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
              key={`video-clip-${update.id}`}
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
                <button
                  type="button"
                  onClick={() => setSelectedClipIndex(index)}
                  className="absolute right-2.5 top-2.5 flex size-8 cursor-pointer items-center justify-center rounded-full bg-white/18 text-white shadow-lg shadow-black/20 backdrop-blur transition hover:bg-brand"
                  aria-label={`Play clip ${update.title}`}
                >
                  <Icon
                    icon="material-symbols:play-arrow-rounded"
                    className="size-5"
                    aria-hidden="true"
                  />
                </button>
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
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const clipRefs = useRef<Array<HTMLElement | null>>([]);
  const canGoPrevious = activeIndex > 0;
  const canGoNext = activeIndex < clips.length - 1;

  const goToClip = useCallback(
    (index: number) => {
      const nextIndex = Math.max(0, Math.min(index, clips.length - 1));
      setActiveIndex(nextIndex);
      clipRefs.current[nextIndex]?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    },
    [clips.length],
  );

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, []);

  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      clipRefs.current[initialIndex]?.scrollIntoView({
        behavior: "auto",
        block: "start",
      });
    });

    return () => window.cancelAnimationFrame(frame);
  }, [initialIndex]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
        return;
      }

      if (event.key === "ArrowDown") {
        goToClip(activeIndex + 1);
      }

      if (event.key === "ArrowUp") {
        goToClip(activeIndex - 1);
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [activeIndex, goToClip, onClose]);

  function handleScroll() {
    const scroller = scrollerRef.current;
    if (!scroller) return;

    const nextIndex = Math.max(
      0,
      Math.min(
        clips.length - 1,
        Math.round(scroller.scrollTop / Math.max(scroller.clientHeight, 1)),
      ),
    );

    setActiveIndex((current) => (current === nextIndex ? current : nextIndex));
  }

  async function shareClip(clip: IssueVideoUpdate) {
    const url = `${window.location.origin}/issues/${clip.issue_slug}#clips`;
    if (navigator.share) {
      await navigator.share({ title: clip.title, url });
      return;
    }
    await navigator.clipboard.writeText(url);
  }

  return (
    <div
      className="fixed inset-0 z-[1200] bg-black/95 text-white backdrop-blur-xl"
      role="dialog"
      aria-modal="true"
      aria-label="Clip viewer"
    >
      <button
        type="button"
        onClick={onClose}
        className="absolute right-4 top-4 z-30 inline-flex size-10 cursor-pointer items-center justify-center rounded-full bg-white/10 text-white ring-1 ring-white/15 transition hover:bg-white/18"
        aria-label="Close clip viewer"
      >
        <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
      </button>

      <div
        ref={scrollerRef}
        onScroll={handleScroll}
        className="h-full snap-y snap-mandatory overflow-y-auto overscroll-contain [scrollbar-width:none]"
      >
        {clips.map((clip, index) => (
          <section
            key={`clip-viewer-${clip.id}`}
            ref={(node) => {
              clipRefs.current[index] = node;
            }}
            className="flex h-[100svh] snap-start items-center justify-center px-0 py-0 sm:px-6 sm:py-8"
          >
            <div className="relative h-full w-full max-w-none sm:h-[min(88svh,48rem)] sm:max-w-[min(86vw,28rem)]">
              <div className="relative h-full w-full overflow-hidden bg-black shadow-2xl shadow-black ring-1 ring-white/12 sm:rounded-[1.35rem]">
                {clip.video_url ? (
                  <video
                    src={clip.video_url}
                    controls
                    autoPlay={index === activeIndex}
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

                <div className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-black via-black/55 to-transparent px-4 pb-[calc(env(safe-area-inset-bottom)+2.75rem)] pt-28 sm:pb-5">
                  <p className="text-[10px] font-black uppercase tracking-[0.16em] text-brand">
                    {clip.issue_topic}
                  </p>
                  <h2 className="mt-2 font-serif text-2xl font-semibold leading-7">
                    {clip.title}
                  </h2>
                  <p className="mt-1 line-clamp-2 text-sm font-medium text-white/72">
                    {clip.caption}
                  </p>
                  <Link
                    href={`/issues/${clip.issue_slug}`}
                    className="pointer-events-auto mt-3 inline-flex h-10 items-center gap-2 rounded-full bg-brand px-4 text-sm font-black text-primary-foreground transition hover:bg-brand/90"
                  >
                    <Icon
                      icon="material-symbols:forum-rounded"
                      className="size-4"
                      aria-hidden="true"
                    />
                    Open room
                  </Link>
                </div>

                <div className="absolute bottom-[calc(env(safe-area-inset-bottom)+13.75rem)] left-4 z-20 flex items-center gap-2 sm:bottom-40">
                  <ClipViewerAction icon="material-symbols:favorite-outline-rounded" label="Like" />
                  <Link
                    href={`/issues/${clip.issue_slug}#discussion`}
                    className="inline-flex size-11 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white shadow-lg shadow-black/20 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand"
                    title="Comment"
                    aria-label="Open comments"
                  >
                    <Icon
                      icon="material-symbols:chat-bubble-outline-rounded"
                      className="size-5"
                      aria-hidden="true"
                    />
                  </Link>
                  <ClipViewerAction
                    icon="material-symbols:ios-share-rounded"
                    label="Share"
                    onClick={() => void shareClip(clip)}
                  />
                  <div className="flex size-11 items-center justify-center">
                    <VideoUpdateReportButton videoUpdateId={clip.id} compact />
                  </div>
                </div>
              </div>
            </div>
          </section>
        ))}
      </div>

      <div className="absolute right-4 top-1/2 z-20 hidden -translate-y-1/2 flex-col gap-2 sm:flex">
        <button
          type="button"
          onClick={() => goToClip(activeIndex - 1)}
          disabled={!canGoPrevious}
          className="inline-flex size-10 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white ring-1 ring-white/15 transition hover:bg-white/18 disabled:cursor-not-allowed disabled:opacity-35"
          aria-label="Previous clip"
        >
          <Icon icon="material-symbols:keyboard-arrow-up-rounded" className="size-6" aria-hidden="true" />
        </button>
        <button
          type="button"
          onClick={() => goToClip(activeIndex + 1)}
          disabled={!canGoNext}
          className="inline-flex size-10 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white ring-1 ring-white/15 transition hover:bg-white/18 disabled:cursor-not-allowed disabled:opacity-35"
          aria-label="Next clip"
        >
          <Icon icon="material-symbols:keyboard-arrow-down-rounded" className="size-6" aria-hidden="true" />
        </button>
      </div>

      <div className="pointer-events-none absolute bottom-[calc(env(safe-area-inset-bottom)+1rem)] right-4 z-20 rounded-full bg-black/45 px-3 py-1 text-[11px] font-bold text-white/70 ring-1 ring-white/10 backdrop-blur">
        {activeIndex + 1} / {clips.length}
      </div>
    </div>
  );
}

function ClipViewerAction({
  icon,
  label,
  onClick,
}: {
  icon: string;
  label: string;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="inline-flex size-11 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white shadow-lg shadow-black/20 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand"
      title={label}
      aria-label={label}
    >
      <Icon icon={icon} className="size-5" aria-hidden="true" />
    </button>
  );
}
