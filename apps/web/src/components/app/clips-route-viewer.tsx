"use client";

import { useRouter } from "next/navigation";

import { FeedClipViewerModal } from "@/components/app/feed-clips-carousel";
import type { IssueVideoUpdate } from "@/lib/crox-video-updates";

export function ClipsRouteViewer({ clips }: { clips: IssueVideoUpdate[] }) {
  const router = useRouter();

  function closeViewer() {
    if (window.history.length > 1) {
      router.back();
      return;
    }

    router.push("/feed");
  }

  return (
    <FeedClipViewerModal clips={clips} initialIndex={0} onClose={closeViewer} />
  );
}
