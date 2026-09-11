"use client";

import { Icon } from "@iconify/react";
import Link from "next/link";
import { useState } from "react";

import { VideoUpdateReportButton } from "@/components/app/video-update-report-button";
import { cn } from "@/lib/utils";

export function CreelActions({
  videoUpdateId,
  shareUrl,
  commentsUrl,
  className,
}: {
  videoUpdateId: string;
  shareUrl: string;
  commentsUrl: string;
  className?: string;
}) {
  const [liked, setLiked] = useState(false);
  const [shared, setShared] = useState(false);

  async function shareCreel() {
    setShared(false);
    const absoluteUrl = new URL(shareUrl, window.location.origin).toString();

    if (navigator.share) {
      await navigator.share({ title: "Croxz issue video", url: absoluteUrl });
      return;
    }

    await navigator.clipboard.writeText(absoluteUrl);
    setShared(true);
  }

  return (
    <div className={cn("flex flex-col items-center gap-3", className)}>
      <button
        type="button"
        className="group flex size-11 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white shadow-lg shadow-black/25 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand sm:size-12"
        onClick={() => setLiked((current) => !current)}
        aria-label={liked ? "Unlike video" : "Like video"}
      >
        <Icon
          icon={liked ? "material-symbols:favorite-rounded" : "material-symbols:favorite-outline-rounded"}
          className="size-6"
          aria-hidden="true"
        />
      </button>
      <Link
        href={commentsUrl}
        className="group flex size-11 items-center justify-center rounded-full bg-black/45 text-white shadow-lg shadow-black/25 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand sm:size-12"
        aria-label="Open comments"
      >
        <Icon icon="material-symbols:mode-comment-outline-rounded" className="size-6" aria-hidden="true" />
      </Link>
      <button
        type="button"
        className="group flex size-11 cursor-pointer items-center justify-center rounded-full bg-black/45 text-white shadow-lg shadow-black/25 ring-1 ring-white/12 backdrop-blur-md transition hover:bg-brand sm:size-12"
        onClick={() => void shareCreel()}
        aria-label={shared ? "Copied link" : "Share video"}
      >
        <Icon icon={shared ? "material-symbols:check-rounded" : "material-symbols:share-rounded"} className="size-6" aria-hidden="true" />
      </button>
      <div className="flex size-11 items-center justify-center sm:size-12">
        <VideoUpdateReportButton videoUpdateId={videoUpdateId} compact />
      </div>
    </div>
  );
}
