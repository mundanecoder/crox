"use client";

import { SignInButton, useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";

import { Article19CommentGate } from "@/components/app/article-19-comment-gate";
import { UserAvatar } from "@/components/app/user-avatar";
import { VideoUpdateReportButton } from "@/components/app/video-update-report-button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createIssueComment,
  deleteIssueComment,
  listIssueComments,
  type PublicIssueComment,
} from "@/lib/crox-issues";
import { acknowledgeArticle19CommentRules } from "@/lib/crox-users";
import type { IssueVideoUpdate } from "@/lib/crox-video-updates";
import { cn } from "@/lib/utils";

export function FeedClipsCarousel({
  videoUpdates,
}: {
  videoUpdates: IssueVideoUpdate[];
}) {
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const {
    selectedClipIndex,
    openClip,
    closeClip,
    syncActiveClip,
  } = useClipQueryParam(videoUpdates);

  function scrollByCard(direction: "previous" | "next") {
    const scroller = scrollerRef.current;
    if (!scroller) return;

    scroller.scrollBy({
      left: direction === "next" ? 344 : -344,
      behavior: "smooth",
    });
  }

  return (
    <section className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
      <div className="mb-3 flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Icon
              icon="material-symbols:movie-rounded"
              className="size-4 text-brand"
              aria-hidden="true"
            />
            Clips
          </div>
          <p className="mt-1 hidden text-xs font-medium text-muted-foreground sm:block">
            Short public updates linked to issue rooms.
          </p>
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
        <div className="relative -mx-4">
          <div className="pointer-events-none absolute inset-y-0 left-0 z-10 hidden w-8 bg-gradient-to-r from-background to-transparent sm:block" />
          <div className="pointer-events-none absolute inset-y-0 right-0 z-10 hidden w-12 bg-gradient-to-l from-background to-transparent sm:block" />
          <div
            ref={scrollerRef}
            className="flex snap-x snap-mandatory gap-3 overflow-x-auto scroll-smooth px-4 pb-3 pr-12 sm:gap-4 md:px-6 md:pr-20 [scrollbar-width:thin] [scrollbar-color:color-mix(in_oklch,var(--brand)_55%,transparent)_transparent]"
          >
            {videoUpdates.map((update, index) => (
              <article
                key={`video-clip-${update.id}`}
                className="group w-40 shrink-0 snap-start overflow-hidden rounded-xl bg-black shadow-lg shadow-black/15 ring-1 ring-white/10 transition hover:-translate-y-0.5 hover:ring-brand/35 sm:w-48 lg:w-56"
              >
                <div className="relative aspect-[9/16] bg-muted/30">
                  <button
                    type="button"
                    onClick={() => openClip(index)}
                    className="block h-full w-full cursor-pointer text-left"
                    aria-label={`Open clip ${update.title}`}
                  >
                    {update.video_url ? (
                      <video
                        src={update.video_url}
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
                  </button>

                  <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black via-black/35 to-black/15" />
                  <div className="pointer-events-none absolute left-2.5 top-2.5 rounded-full bg-white/16 px-2.5 py-1 text-[9px] font-black uppercase tracking-[0.12em] text-white backdrop-blur-md">
                    {update.issue_topic}
                  </div>
                  <button
                    type="button"
                    onClick={() => openClip(index)}
                    className="absolute right-2.5 top-2.5 flex size-8 cursor-pointer items-center justify-center rounded-full bg-white/18 text-white shadow-lg shadow-black/20 backdrop-blur transition hover:scale-105 hover:bg-brand"
                    aria-label={`Play clip ${update.title}`}
                  >
                    <Icon
                      icon="material-symbols:play-arrow-rounded"
                      className="size-5"
                      aria-hidden="true"
                    />
                  </button>
                  <div className="pointer-events-none absolute inset-x-0 bottom-0 p-3 text-white sm:p-3.5">
                    <h2 className="line-clamp-2 text-sm font-black leading-4 sm:text-[15px] sm:leading-5">
                      {update.title}
                    </h2>
                    <p className="mt-1 line-clamp-1 text-[11px] font-semibold text-white/70">
                      {update.issue_location}
                    </p>
                    <Link
                      href={`/issues/${update.issue_slug}`}
                      className="pointer-events-auto mt-2 inline-flex h-8 items-center gap-1.5 rounded-full bg-brand px-2.5 text-xs font-black text-primary-foreground transition hover:bg-brand/90 sm:h-8"
                      aria-label={`Open room for ${update.issue_title}`}
                      title="Open room"
                    >
                      <Icon
                        icon="material-symbols:forum-rounded"
                        className="size-3.5"
                        aria-hidden="true"
                      />
                      <span className="hidden sm:inline">Room</span>
                    </Link>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </div>
      )}

      {selectedClipIndex !== null ? (
        <FeedClipViewerModal
          clips={videoUpdates}
          initialIndex={selectedClipIndex}
          onActiveClipChange={syncActiveClip}
          onClose={closeClip}
        />
      ) : null}
    </section>
  );
}

export function useClipQueryParam(clips: IssueVideoUpdate[]) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const clipId = searchParams.get("clip");
  const selectedClipIndex = clipId
    ? clips.findIndex((clip) => clip.id === clipId)
    : -1;

  const setClipParam = useCallback(
    (nextClipId: string, mode: "push" | "replace") => {
      const params = new URLSearchParams(searchParams.toString());
      params.set("clip", nextClipId);
      const query = params.toString();
      const nextUrl = query ? `${pathname}?${query}` : pathname;

      if (mode === "push") {
        router.push(nextUrl, { scroll: false });
        return;
      }

      router.replace(nextUrl, { scroll: false });
    },
    [pathname, router, searchParams],
  );

  const openClip = useCallback(
    (index: number) => {
      const clip = clips[index];
      if (!clip) return;
      setClipParam(clip.id, "push");
    },
    [clips, setClipParam],
  );

  const syncActiveClip = useCallback(
    (clip: IssueVideoUpdate) => {
      if (searchParams.get("clip") === clip.id) return;
      setClipParam(clip.id, "replace");
    },
    [searchParams, setClipParam],
  );

  const closeClip = useCallback(() => {
    const params = new URLSearchParams(searchParams.toString());
    params.delete("clip");
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  }, [pathname, router, searchParams]);

  return {
    selectedClipIndex: selectedClipIndex >= 0 ? selectedClipIndex : null,
    openClip,
    closeClip,
    syncActiveClip,
  };
}

export function FeedClipViewerModal({
  clips,
  initialIndex,
  onActiveClipChange,
  onClose,
}: {
  clips: IssueVideoUpdate[];
  initialIndex: number;
  onActiveClipChange?: (clip: IssueVideoUpdate) => void;
  onClose: () => void;
}) {
  const [activeIndex, setActiveIndex] = useState(initialIndex);
  const scrollerRef = useRef<HTMLDivElement | null>(null);
  const clipRefs = useRef<Array<HTMLElement | null>>([]);
  const videoRefs = useRef<Array<HTMLVideoElement | null>>([]);
  const scrollFrameRef = useRef<number | null>(null);
  const [commentsOpen, setCommentsOpen] = useState(false);
  const canGoPrevious = activeIndex > 0;
  const canGoNext = activeIndex < clips.length - 1;

  const pauseVideosExcept = useCallback((visibleIndex: number | null) => {
    videoRefs.current.forEach((video, index) => {
      if (!video || index === visibleIndex) return;
      video.pause();
    });
  }, []);

  const playVisibleVideo = useCallback(
    (visibleIndex: number) => {
      pauseVideosExcept(visibleIndex);
      const activeVideo = videoRefs.current[visibleIndex];
      if (!activeVideo) return;

      void activeVideo.play().catch(() => {
        activeVideo.pause();
      });
    },
    [pauseVideosExcept],
  );

  const syncPlaybackToVisibleClip = useCallback(() => {
    const scroller = scrollerRef.current;
    if (!scroller) return;

    const viewport = scroller.getBoundingClientRect();
    let mostVisibleIndex = activeIndex;
    let mostVisibleRatio = 0;

    clipRefs.current.forEach((clip, index) => {
      if (!clip) return;

      const rect = clip.getBoundingClientRect();
      const visibleTop = Math.max(rect.top, viewport.top);
      const visibleBottom = Math.min(rect.bottom, viewport.bottom);
      const visibleHeight = Math.max(0, visibleBottom - visibleTop);
      const ratio = visibleHeight / Math.max(rect.height, 1);

      if (ratio > mostVisibleRatio) {
        mostVisibleRatio = ratio;
        mostVisibleIndex = index;
      }
    });

    if (mostVisibleRatio < 0.55) {
      pauseVideosExcept(null);
      return;
    }

    setActiveIndex((current) =>
      current === mostVisibleIndex ? current : mostVisibleIndex,
    );
    playVisibleVideo(mostVisibleIndex);
  }, [activeIndex, pauseVideosExcept, playVisibleVideo]);

  const goToClip = useCallback(
    (index: number) => {
      const nextIndex = Math.max(0, Math.min(index, clips.length - 1));
      setActiveIndex(nextIndex);
      setCommentsOpen(false);
      pauseVideosExcept(nextIndex);
      clipRefs.current[nextIndex]?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
    },
    [clips.length, pauseVideosExcept],
  );

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    const videos = videoRefs.current;
    document.body.style.overflow = "hidden";
    return () => {
      if (scrollFrameRef.current !== null) {
        window.cancelAnimationFrame(scrollFrameRef.current);
      }
      videos.forEach((video) => {
        video?.pause();
      });
      document.body.style.overflow = previousOverflow;
    };
  }, []);

  useEffect(() => {
    const frame = window.requestAnimationFrame(() => {
      clipRefs.current[initialIndex]?.scrollIntoView({
        behavior: "auto",
        block: "start",
      });
      playVisibleVideo(initialIndex);
    });

    return () => window.cancelAnimationFrame(frame);
  }, [initialIndex, playVisibleVideo]);

  useEffect(() => {
    playVisibleVideo(activeIndex);
    const activeClip = clips[activeIndex];
    if (activeClip) {
      onActiveClipChange?.(activeClip);
    }
  }, [activeIndex, clips, onActiveClipChange, playVisibleVideo]);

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
    if (scrollFrameRef.current !== null) {
      window.cancelAnimationFrame(scrollFrameRef.current);
    }
    scrollFrameRef.current = window.requestAnimationFrame(() => {
      syncPlaybackToVisibleClip();
      scrollFrameRef.current = null;
    });
  }

  async function shareClip(clip: IssueVideoUpdate) {
    const url = `${window.location.origin}/issues/${clip.issue_slug}?clip=${clip.id}`;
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
            className="grid h-[100svh] snap-start grid-cols-1 items-center justify-center px-0 py-0 sm:px-6 sm:py-8 lg:grid-cols-[minmax(13rem,18rem)_minmax(0,28rem)_4.5rem] lg:gap-5 xl:grid-cols-[minmax(16rem,21rem)_minmax(0,30rem)_4.5rem]"
          >
            <ClipIssueContext clip={clip} />
            <div className="relative h-full w-full max-w-none sm:h-[min(88svh,48rem)] sm:max-w-[min(86vw,28rem)] lg:justify-self-center">
              <div className="relative h-full w-full overflow-hidden bg-black shadow-2xl shadow-black ring-1 ring-white/12 sm:rounded-[1.35rem]">
                {clip.video_url ? (
                  <video
                    ref={(node) => {
                      videoRefs.current[index] = node;
                    }}
                    src={clip.video_url}
                    controls
                    playsInline
                    preload="metadata"
                    onPlay={() => {
                      setActiveIndex(index);
                      pauseVideosExcept(index);
                    }}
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
                    className="pointer-events-auto mt-3 inline-flex h-10 items-center gap-2 rounded-full bg-brand px-4 text-sm font-black text-primary-foreground transition hover:bg-brand/90 lg:hidden"
                  >
                    <Icon
                      icon="material-symbols:forum-rounded"
                      className="size-4"
                      aria-hidden="true"
                    />
                    Open room
                  </Link>
                </div>

                <div className="absolute bottom-[calc(env(safe-area-inset-bottom)+13.75rem)] left-4 z-20 lg:hidden">
                  <ClipActionRail
                    clip={clip}
                    orientation="row"
                    onCommentsClick={() => setCommentsOpen(true)}
                    onShare={() => void shareClip(clip)}
                  />
                </div>
              </div>
            </div>
            <ClipActionRail
              clip={clip}
              orientation="column"
              onCommentsClick={() => setCommentsOpen(true)}
              onShare={() => void shareClip(clip)}
              className="hidden lg:flex"
            />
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

      {commentsOpen ? (
        <ClipCommentsPanel
          clip={clips[activeIndex]}
          onClose={() => setCommentsOpen(false)}
        />
      ) : null}
    </div>
  );
}

function ClipIssueContext({ clip }: { clip: IssueVideoUpdate }) {
  return (
    <aside className="hidden min-w-0 self-end pb-10 text-white lg:block">
      <div className="space-y-4">
        <Link
          href={`/issues/${clip.issue_slug}`}
          className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 text-xs font-black text-white ring-1 ring-white/12 backdrop-blur transition hover:bg-brand"
        >
          <Icon icon="material-symbols:forum-rounded" className="size-4" aria-hidden="true" />
          Open linked room
        </Link>

        <div>
          <p className="text-[10px] font-black uppercase tracking-[0.18em] text-brand">
            {clip.issue_topic}
          </p>
          <h2 className="mt-2 line-clamp-3 font-serif text-2xl font-semibold leading-8">
            {clip.issue_title}
          </h2>
          <p className="mt-2 line-clamp-2 text-sm font-medium leading-6 text-white/64">
            {clip.issue_location}
          </p>
        </div>

        <div className="rounded-2xl bg-white/8 p-3 ring-1 ring-white/10 backdrop-blur-md">
          <div className="flex items-center gap-3">
            <UserAvatar
              imageUrl={clip.creator_avatar_url}
              name={clip.creator_display_name}
              size="md"
              className="ring-2 ring-white/12"
            />
            <div className="min-w-0">
              <p className="truncate text-sm font-black">
                {clip.creator_display_name || "Croxz user"}
              </p>
              <p className="truncate text-xs font-semibold text-white/54">
                {clip.creator_handle ? `@${clip.creator_handle}` : "Clip creator"}
              </p>
            </div>
          </div>
          <p className="mt-3 line-clamp-3 text-sm leading-6 text-white/70">
            {clip.caption || "Public update linked to this issue room."}
          </p>
        </div>
      </div>
    </aside>
  );
}

function ClipActionRail({
  clip,
  orientation,
  onCommentsClick,
  onShare,
  className,
}: {
  clip: IssueVideoUpdate;
  orientation: "row" | "column";
  onCommentsClick: () => void;
  onShare: () => void;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "items-center gap-3 text-white",
        orientation === "row" ? "flex flex-row" : "flex flex-col self-end pb-10",
        className,
      )}
    >
      <ClipViewerAction
        icon="material-symbols:favorite-outline-rounded"
        label="Like"
        caption="Like"
      />
      <ClipViewerAction
        icon="material-symbols:chat-bubble-outline-rounded"
        label="Comments"
        caption="Comment"
        onClick={onCommentsClick}
      />
      <ClipViewerAction
        icon="material-symbols:ios-share-rounded"
        label="Share"
        caption="Share"
        onClick={onShare}
      />
      <div className="flex flex-col items-center gap-1">
        <VideoUpdateReportButton videoUpdateId={clip.id} compact />
        <span className="text-[11px] font-bold text-white/72">Report</span>
      </div>
    </div>
  );
}

function ClipCommentsPanel({
  clip,
  onClose,
}: {
  clip: IssueVideoUpdate;
  onClose: () => void;
}) {
  const { getToken, isSignedIn } = useAuth();
  const { user } = useUser();
  const { user: croxUser, refresh } = useCurrentCroxUser();
  const currentUserName =
    user?.fullName || user?.username || user?.primaryEmailAddress?.emailAddress || "Croxz user";
  const [comments, setComments] = useState<PublicIssueComment[]>([]);
  const [body, setBody] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isGateOpen, setIsGateOpen] = useState(false);
  const [isAcknowledging, setIsAcknowledging] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [gateErrorMessage, setGateErrorMessage] = useState<string | null>(null);

  const loadComments = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const issueComments = await listIssueComments(clip.issue_slug);
      setComments(issueComments);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Comments could not be loaded.",
      );
    } finally {
      setIsLoading(false);
    }
  }, [clip.issue_slug]);

  useEffect(() => {
    let isCancelled = false;

    async function fetchInitialComments() {
      try {
        const issueComments = await listIssueComments(clip.issue_slug);
        if (isCancelled) return;
        setComments(issueComments);
        setErrorMessage(null);
      } catch (error) {
        if (isCancelled) return;
        setErrorMessage(
          error instanceof Error ? error.message : "Comments could not be loaded.",
        );
      } finally {
        if (!isCancelled) {
          setIsLoading(false);
        }
      }
    }

    void fetchInitialComments();
    return () => {
      isCancelled = true;
    };
  }, [clip.issue_slug]);

  async function submitComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    if (!isSignedIn) {
      setErrorMessage("Sign in to comment on this issue clip.");
      return;
    }

    if (body.trim().length < 2) {
      setErrorMessage("Add a comment before posting.");
      return;
    }

    if (!croxUser?.article_19_comment_acknowledged_at) {
      setGateErrorMessage(null);
      setIsGateOpen(true);
      return;
    }

    await postComment();
  }

  async function postComment() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to comment on this issue clip.");
      return;
    }

    setIsSubmitting(true);
    try {
      const comment = await createIssueComment(
        clip.issue_slug,
        { body: body.trim() },
        getToken,
      );
      setComments((current) => [...current, comment]);
      setBody("");
      void loadComments();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Comment could not be posted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function confirmArticle19AndSubmit() {
    if (!isSignedIn) {
      setGateErrorMessage("Sign in to continue.");
      return;
    }

    setGateErrorMessage(null);
    setIsAcknowledging(true);
    try {
      await acknowledgeArticle19CommentRules(getToken);
      await refresh();
      setIsGateOpen(false);
      await postComment();
    } catch (error) {
      setGateErrorMessage(
        error instanceof Error
          ? error.message
          : "Comment acknowledgement could not be saved.",
      );
    } finally {
      setIsAcknowledging(false);
    }
  }

  return (
    <>
      <aside className="fixed inset-x-0 bottom-0 z-[1250] flex max-h-[74svh] flex-col overflow-hidden rounded-t-2xl bg-[#202020]/96 text-white shadow-2xl shadow-black/50 ring-1 ring-white/12 backdrop-blur-xl lg:bottom-6 lg:left-auto lg:right-6 lg:top-6 lg:h-auto lg:max-h-[calc(100svh-3rem)] lg:w-[28rem] lg:rounded-2xl">
        <div className="flex shrink-0 items-center justify-between gap-3 border-b border-white/12 px-4 py-3">
          <h2 className="text-lg font-black">
            Comments{" "}
            <span className="text-sm font-bold text-white/55">
              {isLoading ? "..." : comments.length}
            </span>
          </h2>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => void loadComments()}
              className="inline-flex size-8 cursor-pointer items-center justify-center rounded-full text-white/75 transition hover:bg-white/10 hover:text-white"
              aria-label="Refresh comments"
            >
              <Icon
                icon="material-symbols:refresh-rounded"
                className={cn("size-5", isLoading && "animate-spin")}
                aria-hidden="true"
              />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="inline-flex size-8 cursor-pointer items-center justify-center rounded-full text-white/75 transition hover:bg-white/10 hover:text-white"
              aria-label="Close comments"
            >
              <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
            </button>
          </div>
        </div>

        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto px-4 py-4">
          {errorMessage ? (
            <div className="rounded-xl bg-destructive/12 px-3 py-2 text-sm font-semibold text-red-200 ring-1 ring-destructive/25">
              {errorMessage}
            </div>
          ) : null}
          {isLoading ? (
            <div className="space-y-4">
              {Array.from({ length: 3 }).map((_, index) => (
                <div key={`comment-loading-${index}`} className="flex gap-3">
                  <div className="size-8 shrink-0 animate-pulse rounded-full bg-white/12" />
                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="h-3 w-32 animate-pulse rounded bg-white/12" />
                    <div className="h-4 w-full animate-pulse rounded bg-white/10" />
                    <div className="h-4 w-2/3 animate-pulse rounded bg-white/10" />
                  </div>
                </div>
              ))}
            </div>
          ) : comments.length === 0 ? (
            <div className="rounded-xl bg-white/7 px-4 py-6 text-center ring-1 ring-white/10">
              <Icon
                icon="material-symbols:chat-bubble-outline-rounded"
                className="mx-auto size-7 text-white/45"
                aria-hidden="true"
              />
              <h3 className="mt-2 text-sm font-black">No comments yet</h3>
              <p className="mt-1 text-sm font-medium leading-5 text-white/58">
                Start the discussion for this clip&apos;s issue room.
              </p>
            </div>
          ) : (
            comments.map((comment) => (
              <ClipCommentItem
                key={comment.id}
                comment={comment}
                onDeleted={() => void loadComments()}
              />
            ))
          )}
        </div>

        <div className="shrink-0 border-t border-white/12 px-4 pb-[calc(env(safe-area-inset-bottom)+0.75rem)] pt-3 lg:pb-3">
          {isSignedIn ? (
            <form onSubmit={submitComment} className="flex items-end gap-3">
              <UserAvatar
                imageUrl={user?.imageUrl}
                name={currentUserName}
                size="sm"
              />
              <label className="sr-only" htmlFor="clip-comment-input">
                Add a comment
              </label>
              <textarea
                id="clip-comment-input"
                value={body}
                onChange={(event) => setBody(event.target.value)}
                rows={1}
                placeholder="Add a comment..."
                className="min-h-10 min-w-0 flex-1 resize-none border-b border-white/24 bg-transparent py-2 text-sm font-semibold leading-5 text-white outline-none transition placeholder:text-white/45 focus-visible:border-brand"
              />
              <button
                type="submit"
                disabled={isSubmitting || isAcknowledging}
                className="inline-flex size-10 shrink-0 cursor-pointer items-center justify-center rounded-full bg-brand text-primary-foreground transition hover:bg-brand/90 disabled:cursor-not-allowed disabled:opacity-55"
                aria-label="Post comment"
              >
                <Icon
                  icon={
                    isSubmitting
                      ? "material-symbols:progress-activity"
                      : "material-symbols:send-rounded"
                  }
                  className={cn("size-5", isSubmitting && "animate-spin")}
                  aria-hidden="true"
                />
              </button>
            </form>
          ) : (
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-white/58">
                Sign in to comment on this issue clip.
              </p>
              <SignInButton
                mode="redirect"
                forceRedirectUrl={`/issues/${clip.issue_slug}#discussion`}
              >
                <button
                  type="button"
                  className="h-9 shrink-0 rounded-full bg-brand px-4 text-sm font-black text-primary-foreground transition hover:bg-brand/90"
                >
                  Sign in
                </button>
              </SignInButton>
            </div>
          )}
        </div>
      </aside>
      <Article19CommentGate
        open={isGateOpen}
        isSaving={isAcknowledging}
        errorMessage={gateErrorMessage}
        onCancel={() => setIsGateOpen(false)}
        onConfirm={() => void confirmArticle19AndSubmit()}
      />
    </>
  );
}

function ClipCommentItem({
  comment,
  onDeleted,
  depth = 0,
}: {
  comment: PublicIssueComment;
  onDeleted: () => void;
  depth?: number;
}) {
  const { getToken, isSignedIn } = useAuth();
  const { user: croxUser } = useCurrentCroxUser();
  const [isDeleting, setIsDeleting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const replies = depth < 2 ? comment.replies ?? [] : [];
  const isDeleted = comment.status === "deleted";
  const canDelete = !isDeleted && croxUser?.id === comment.author_user_id;

  async function deleteOwnComment() {
    if (!isSignedIn) {
      setErrorMessage("Sign in to delete your comment.");
      return;
    }

    if (!window.confirm("Delete this comment?")) return;

    setErrorMessage(null);
    setIsDeleting(true);
    try {
      await deleteIssueComment(comment.id, getToken);
      onDeleted();
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Comment could not be deleted.",
      );
    } finally {
      setIsDeleting(false);
    }
  }

  return (
    <article className={cn("flex gap-3", depth > 0 && "ml-8 border-l border-white/10 pl-3")}>
      <UserAvatar
        imageUrl={isDeleted ? undefined : comment.author_avatar_url ?? undefined}
        name={isDeleted ? "Deleted comment" : comment.author_display_name}
        size="sm"
      />
      <div className="min-w-0 flex-1">
        <div className="flex min-w-0 items-center gap-1.5">
          <p className="truncate text-xs font-black">
            {isDeleted ? "Deleted comment" : `@${comment.author_handle}`}
          </p>
          <p className="shrink-0 text-xs font-semibold text-white/45">
            {formatCommentTime(comment.created_at)}
          </p>
        </div>
        <p
          className={cn(
            "mt-1 whitespace-pre-wrap text-sm font-semibold leading-5 text-white/88",
            isDeleted && "italic text-white/50",
          )}
        >
          {comment.body}
        </p>
        {errorMessage ? (
          <p className="mt-2 rounded-lg bg-destructive/12 px-2 py-1 text-xs font-semibold text-red-200 ring-1 ring-destructive/20">
            {errorMessage}
          </p>
        ) : null}
        {!isDeleted ? (
          <div className="mt-2 flex items-center gap-4 text-xs font-bold text-white/58">
            <span className="inline-flex items-center gap-1">
              <Icon
                icon="material-symbols:thumb-up-outline-rounded"
                className="size-4"
                aria-hidden="true"
              />
              {comment.support_count}
            </span>
            {canDelete ? (
              <button
                type="button"
                onClick={() => void deleteOwnComment()}
                disabled={isDeleting}
                className="inline-flex cursor-pointer items-center gap-1 text-red-200 transition hover:text-red-100 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <Icon
                  icon="material-symbols:delete-outline-rounded"
                  className="size-4"
                  aria-hidden="true"
                />
                {isDeleting ? "Deleting" : "Delete"}
              </button>
            ) : null}
            <Link
              href={`/issues/${comment.issue_slug}#discussion`}
              className="transition hover:text-white"
            >
              Reply in room
            </Link>
          </div>
        ) : null}
        {replies.length > 0 ? (
          <div className="mt-4 space-y-4">
            {replies.map((reply) => (
              <ClipCommentItem
                key={reply.id}
                comment={reply}
                onDeleted={onDeleted}
                depth={depth + 1}
              />
            ))}
          </div>
        ) : null}
      </div>
    </article>
  );
}

function formatCommentTime(value: string) {
  const timestamp = new Date(value).getTime();
  if (Number.isNaN(timestamp)) return "";
  const seconds = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
  if (seconds < 60) return "Just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 30) return `${days}d ago`;
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
  }).format(new Date(value));
}

function ClipViewerAction({
  icon,
  label,
  caption,
  onClick,
}: {
  icon: string;
  label: string;
  caption?: string;
  onClick?: () => void;
}) {
  return (
    <div className="flex flex-col items-center gap-1">
      <button
        type="button"
        onClick={onClick}
        className="inline-flex size-11 cursor-pointer items-center justify-center rounded-full bg-white/12 text-white shadow-lg shadow-black/20 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand sm:size-12"
        title={label}
        aria-label={label}
      >
        <Icon icon={icon} className="size-5 sm:size-6" aria-hidden="true" />
      </button>
      {caption ? (
        <span className="text-[11px] font-bold text-white/72">{caption}</span>
      ) : null}
    </div>
  );
}
