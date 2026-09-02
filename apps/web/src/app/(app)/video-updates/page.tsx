"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  type ChangeEvent,
  type FormEvent,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import type { CroxUser } from "@/lib/crox-permissions";
import { listPublicIssues, type Issue } from "@/lib/crox-issues";
import {
  createIssueVideoUpdate,
  listVideoUpdates,
  readVideoDimensions,
  uploadIssueVideoUpdate,
  type IssueVideoUpdate,
  type VideoDimensions,
} from "@/lib/crox-video-updates";
import { cn } from "@/lib/utils";

const allowedVideoTypes = ["video/mp4", "video/webm", "video/quicktime"];
const maxVideoSizeBytes = 200 * 1024 * 1024;

export default function VideoUpdatesPage() {
  const { getToken } = useAuth();
  const { user: croxUser } = useCurrentCroxUser();
  const router = useRouter();
  const searchParams = useSearchParams();
  const issueFromQuery = searchParams.get("issue") ?? "";
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [updates, setUpdates] = useState<IssueVideoUpdate[]>([]);
  const [selectedIssueSlug, setSelectedIssueSlug] = useState("");
  const [title, setTitle] = useState("");
  const [caption, setCaption] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dimensions, setDimensions] = useState<VideoDimensions | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploadPercent, setUploadPercent] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;

    async function load() {
      setIsLoading(true);
      setErrorMessage(null);
      try {
        const [issueRows, updatePage] = await Promise.all([
          listPublicIssues(),
          listVideoUpdates({ limit: 30 }),
        ]);
        if (!alive) return;
        setIssues(issueRows);
        setUpdates(updatePage.items);
        setSelectedIssueSlug((current) => {
          if (current) return current;
          if (issueRows.some((issue) => issue.slug === issueFromQuery)) {
            return issueFromQuery;
          }
          return issueRows[0]?.slug || "";
        });
      } catch (error) {
        if (!alive) return;
        setErrorMessage(
          error instanceof Error ? error.message : "Video updates could not be loaded.",
        );
      } finally {
        if (alive) setIsLoading(false);
      }
    }

    void load();
    return () => {
      alive = false;
    };
  }, [issueFromQuery]);

  const selectedIssue = useMemo(
    () => issues.find((issue) => issue.slug === selectedIssueSlug) ?? null,
    [issues, selectedIssueSlug],
  );
  const uploadRestriction = useMemo(
    () => getVideoUploadRestriction(croxUser),
    [croxUser],
  );
  const isUploadRestricted = uploadRestriction !== null;

  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  function clearSelectedVideo() {
    setFile(null);
    setDimensions(null);
    setPreviewUrl((current) => {
      if (current) URL.revokeObjectURL(current);
      return null;
    });
    setUploadPercent(0);
    setErrorMessage(null);
    setStatusMessage(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  async function onFileChange(event: ChangeEvent<HTMLInputElement>) {
    const selectedFile = event.target.files?.[0] ?? null;
    clearSelectedVideo();
    setErrorMessage(null);
    setStatusMessage(null);
    setUploadPercent(0);

    if (!selectedFile) return;
    if (!allowedVideoTypes.includes(selectedFile.type)) {
      setErrorMessage("Choose an MP4, WebM, or MOV video.");
      return;
    }
    if (selectedFile.size > maxVideoSizeBytes) {
      setErrorMessage("Video updates must be 200 MB or smaller.");
      return;
    }

    try {
      const nextDimensions = await readVideoDimensions(selectedFile);
      if (nextDimensions.width >= nextDimensions.height) {
        setErrorMessage("Choose a vertical portrait video.");
        return;
      }
      if (nextDimensions.height / nextDimensions.width > 2.4) {
        setErrorMessage("This video is too tall for the update feed.");
        return;
      }
      setFile(selectedFile);
      setDimensions(nextDimensions);
      setPreviewUrl(URL.createObjectURL(selectedFile));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Video metadata could not be read.",
      );
    }
  }

  async function submitVideoUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!selectedIssue) {
      setErrorMessage("Choose the issue this video update belongs to.");
      return;
    }
    if (uploadRestriction) {
      setErrorMessage(uploadRestriction.message);
      return;
    }
    if (title.trim().length < 3) {
      setErrorMessage("Add a short title for this video update.");
      return;
    }
    if (!file || !dimensions) {
      setErrorMessage("Choose a vertical video before submitting.");
      return;
    }

    setIsSubmitting(true);
    setUploadPercent(0);
    try {
      const uploaded = await uploadIssueVideoUpdate(
        selectedIssue.slug,
        file,
        dimensions,
        getToken,
        setUploadPercent,
      );
      await createIssueVideoUpdate(
        selectedIssue.slug,
        {
          title: title.trim(),
          caption: caption.trim(),
          video_storage_key: uploaded.storage_key,
          video_file_name: uploaded.file_name,
          video_content_type: uploaded.content_type,
          video_size_bytes: uploaded.size_bytes,
          video_width: uploaded.video_width,
          video_height: uploaded.video_height,
        },
        getToken,
      );
      setTitle("");
      setCaption("");
      setFile(null);
      setDimensions(null);
      setPreviewUrl((current) => {
        if (current) URL.revokeObjectURL(current);
        return null;
      });
      setUploadPercent(0);
      setStatusMessage("Video update published to Feed.");
      router.push("/feed");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Video update could not be submitted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Video updates
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Issue-linked field videos.
            </h1>
          </div>
          <Button size="sm" variant="secondary" className="rounded-lg" asChild>
            <Link href="/rooms">
              <Icon icon="material-symbols:forum-rounded" className="size-4" aria-hidden="true" />
              Browse issues
            </Link>
          </Button>
        </div>
      </header>

      <main className="space-y-5 px-4 py-5 pb-24">
        <section className="rounded-xl border border-border/30 bg-muted/10 p-4 dark:border-white/8">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold">Create content</h2>
              <p className="mt-1 text-sm leading-6 text-muted-foreground">
                Publish a vertical video update linked to an approved issue.
              </p>
            </div>
            <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-brand">
              Video update
            </span>
          </div>

          <div className="mt-4 grid gap-2 sm:grid-cols-3">
            <ContentChoice
              icon="material-symbols:smart-display-rounded"
              label="Video update"
              active
            />
            <ContentChoice icon="material-symbols:article-rounded" label="Article" />
            <ContentChoice icon="material-symbols:add-photo-alternate-rounded" label="Photo story" />
          </div>

          <form onSubmit={submitVideoUpdate} className="mt-5 space-y-4">
            {uploadRestriction ? (
              <div className="rounded-lg border border-destructive/25 bg-destructive/10 p-3 text-sm text-destructive">
                <div className="flex items-start gap-2">
                  <Icon
                    icon="material-symbols:lock-clock-rounded"
                    className="mt-0.5 size-4 shrink-0"
                    aria-hidden="true"
                  />
                  <div className="min-w-0">
                    <p className="font-bold">{uploadRestriction.title}</p>
                    <p className="mt-1 leading-6">{uploadRestriction.message}</p>
                  </div>
                </div>
              </div>
            ) : null}

            <label className="block">
              <span className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Issue room
              </span>
              <select
                value={selectedIssueSlug}
                onChange={(event) => setSelectedIssueSlug(event.target.value)}
                className="mt-2 h-11 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                disabled={isSubmitting || isUploadRestricted || issues.length === 0}
              >
                {issues.length === 0 ? <option>No approved issues found</option> : null}
                {issues.map((issue) => (
                  <option key={issue.slug} value={issue.slug}>
                    {issue.title}
                  </option>
                ))}
              </select>
            </label>

            {selectedIssue ? (
              <div className="rounded-lg bg-background/70 p-3 ring-1 ring-border/20">
                <p className="truncate text-sm font-bold">{selectedIssue.title}</p>
                <p className="mt-1 text-xs font-semibold text-muted-foreground">
                  {selectedIssue.location} · {selectedIssue.topic}
                </p>
              </div>
            ) : null}

            <label className="block">
              <span className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Title
              </span>
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="What changed on the ground?"
                className="mt-2 h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand"
                disabled={isSubmitting || isUploadRestricted}
              />
            </label>

            <label className="block">
              <span className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Caption
              </span>
              <textarea
                value={caption}
                onChange={(event) => setCaption(event.target.value)}
                placeholder="Add context, timing, or what viewers should notice."
                className="mt-2 min-h-24 w-full resize-y rounded-lg bg-background px-3 py-3 text-sm font-medium leading-6 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand"
                disabled={isSubmitting || isUploadRestricted}
              />
            </label>

            <label className="block">
              <span className="text-xs font-bold uppercase tracking-[0.12em] text-muted-foreground">
                Vertical video
              </span>
              <input
                ref={fileInputRef}
                type="file"
                accept="video/mp4,video/webm,video/quicktime"
                onChange={onFileChange}
                className="mt-2 block h-11 w-full cursor-pointer rounded-lg bg-background text-xs font-semibold text-muted-foreground file:mr-3 file:h-11 file:cursor-pointer file:border-0 file:bg-brand file:px-3 file:text-xs file:font-black file:text-primary-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                disabled={isSubmitting || isUploadRestricted}
              />
            </label>

            <div className="overflow-hidden rounded-xl bg-background ring-1 ring-border/25 dark:ring-white/8">
              <div className="mx-auto aspect-[9/16] max-h-[30rem] max-w-[17rem] bg-muted/25">
                {previewUrl ? (
                  <video
                    src={previewUrl}
                    controls
                    muted
                    playsInline
                    preload="metadata"
                    className="h-full w-full bg-black object-cover"
                  />
                ) : (
                  <div className="flex h-full flex-col items-center justify-center gap-2 px-4 text-center text-muted-foreground">
                    <Icon icon="material-symbols:smart-display-rounded" className="size-7 text-brand" aria-hidden="true" />
                    <p className="text-xs font-bold">Preview appears here</p>
                    <p className="text-[11px] leading-5">
                      Choose a portrait video to check framing before upload.
                    </p>
                  </div>
                )}
              </div>
              {file && dimensions ? (
                <div className="flex items-center justify-between gap-3 border-t border-border/25 px-3 py-2 text-xs font-semibold text-muted-foreground dark:border-white/8">
                  <div className="min-w-0">
                    <p className="truncate">{file.name}</p>
                    <p className="mt-0.5">
                      {dimensions.width}x{dimensions.height} · {formatBytes(file.size)}
                    </p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    className="h-8 shrink-0 rounded-lg px-2.5 text-[11px] font-black"
                    onClick={clearSelectedVideo}
                    disabled={isSubmitting}
                  >
                    <Icon icon="material-symbols:close-rounded" className="size-3.5" aria-hidden="true" />
                    Remove
                  </Button>
                </div>
              ) : null}
            </div>

            {file && dimensions ? (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-brand/8 px-3 py-2 text-xs font-semibold text-brand ring-1 ring-brand/15">
                <span className="min-w-0 truncate">Ready to submit: {file.name}</span>
                <button
                  type="button"
                  onClick={clearSelectedVideo}
                  disabled={isSubmitting}
                  className="cursor-pointer font-black text-brand underline-offset-4 transition hover:underline disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Remove video
                </button>
              </div>
            ) : null}

            {isSubmitting ? (
              <div className="h-2 overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full bg-brand transition-all"
                  style={{ width: `${uploadPercent}%` }}
                />
              </div>
            ) : null}

            {errorMessage ? (
              <p className="rounded-lg bg-destructive/10 px-3 py-2 text-sm font-semibold text-destructive ring-1 ring-destructive/20">
                {errorMessage}
              </p>
            ) : null}
            {statusMessage ? (
              <p className="rounded-lg bg-brand/10 px-3 py-2 text-sm font-semibold text-brand ring-1 ring-brand/20">
                {statusMessage}
              </p>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs leading-5 text-muted-foreground">
                People can report unsafe or incorrect videos for moderator action.
              </p>
              <Button
                type="submit"
                className="rounded-lg bg-brand text-primary-foreground hover:bg-brand/90"
                disabled={isSubmitting || isUploadRestricted || isLoading || issues.length === 0}
              >
                <Icon icon="material-symbols:upload-rounded" className="size-4" aria-hidden="true" />
                {isSubmitting ? "Submitting" : "Submit video update"}
              </Button>
            </div>
          </form>
        </section>

        <section>
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-sm font-bold">Approved video updates</h2>
            <span className="text-xs font-semibold text-muted-foreground">
              {updates.length} visible
            </span>
          </div>

          {isLoading ? (
            <div className="grid gap-3 sm:grid-cols-2">
              {Array.from({ length: 4 }).map((_, index) => (
                <div
                  key={index}
                  className="aspect-[9/14] animate-pulse rounded-xl bg-muted/30 ring-1 ring-border/20"
                />
              ))}
            </div>
          ) : null}

          {!isLoading && updates.length === 0 ? (
            <div className="rounded-xl border border-border/30 bg-background p-5 dark:border-white/8">
              <span className="flex size-9 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:smart-display-rounded" className="size-4" aria-hidden="true" />
              </span>
              <h3 className="mt-3 text-sm font-bold">No approved video updates yet.</h3>
              <p className="mt-1 text-sm leading-6 text-muted-foreground">
                Published videos appear here and in the Feed clips row.
              </p>
            </div>
          ) : null}

          <div className="grid gap-3 sm:grid-cols-2">
            {updates.map((update) => (
              <article
                key={update.id}
                className="overflow-hidden rounded-xl border border-border/30 bg-background dark:border-white/8"
              >
                <div className="aspect-[9/16] bg-muted/30">
                  {update.video_url ? (
                    <video
                      src={update.video_url}
                      controls
                      preload="metadata"
                      className="h-full w-full bg-black object-cover"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center text-sm font-semibold text-muted-foreground">
                      Video unavailable
                    </div>
                  )}
                </div>
                <div className="space-y-3 p-4">
                  <div className="flex items-start gap-2.5">
                    <UserAvatar
                      imageUrl={update.creator_avatar_url}
                      name={update.creator_display_name}
                      size="sm"
                    />
                    <div className="min-w-0">
                      <h3 className="line-clamp-2 text-sm font-bold">{update.title}</h3>
                      <p className="mt-1 truncate text-xs font-semibold text-muted-foreground">
                        {update.creator_display_name} · {formatDate(update.created_at)}
                      </p>
                    </div>
                  </div>
                  {update.caption ? (
                    <p className="line-clamp-3 text-sm leading-6 text-muted-foreground">
                      {update.caption}
                    </p>
                  ) : null}
                  <Link
                    href={`/issues/${update.issue_slug}`}
                    className="inline-flex max-w-full items-center gap-1.5 text-xs font-black text-brand transition hover:text-foreground"
                  >
                    <span className="truncate">{update.issue_title}</span>
                    <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5 shrink-0" aria-hidden="true" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </section>
      </main>
    </>
  );
}

function ContentChoice({
  icon,
  label,
  active = false,
}: {
  icon: string;
  label: string;
  active?: boolean;
}) {
  return (
    <button
      type="button"
      disabled={!active}
      className={cn(
        "flex h-12 items-center gap-2 rounded-lg px-3 text-left text-sm font-bold ring-1 ring-border/25 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
        active
          ? "cursor-default bg-brand/10 text-brand ring-brand/20"
          : "cursor-not-allowed bg-background/50 text-muted-foreground opacity-60",
      )}
    >
      <Icon icon={icon} className="size-4 shrink-0" aria-hidden="true" />
      {label}
    </button>
  );
}

function getVideoUploadRestriction(user: CroxUser | null) {
  if (!user) return null;
  const reason =
    user.video_upload_restriction_reason ||
    "A moderator needs to review recent clip reports.";

  if (user.video_upload_blocked_at) {
    return {
      title: "Video uploads blocked",
      message: `You cannot upload new clips right now. ${reason}`,
    };
  }

  if (!user.video_upload_paused_until) return null;
  const pausedUntilTime = new Date(user.video_upload_paused_until).getTime();
  if (!Number.isFinite(pausedUntilTime) || pausedUntilTime <= Date.now()) {
    return null;
  }

  return {
    title: "Video uploads paused",
    message: `You can upload clips again after ${formatDateTime(
      user.video_upload_paused_until,
    )}. ${reason}`,
  };
}

function formatBytes(bytes: number) {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${Math.round(bytes / (1024 * 1024))} MB`;
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}
