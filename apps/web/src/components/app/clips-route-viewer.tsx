"use client";

import { useRouter } from "next/navigation";

import {
  FeedClipViewerModal,
  useClipQueryParam,
} from "@/components/app/feed-clips-carousel";
import type { IssueVideoUpdate } from "@/lib/crox-video-updates";

export function ClipsRouteViewer({ clips }: { clips: IssueVideoUpdate[] }) {
  const router = useRouter();
  const { selectedClipIndex, syncActiveClip } = useClipQueryParam(clips);

  function closeViewer() {
    if (window.history.length > 1) {
      router.back();
      return;
    }

    window.location.replace("/feed");
  }

  return (
    <FeedClipViewerModal
      clips={clips}
      initialIndex={selectedClipIndex ?? 0}
      onActiveClipChange={syncActiveClip}
      onClose={closeViewer}
    />
  );
}
