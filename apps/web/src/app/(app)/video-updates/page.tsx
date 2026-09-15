"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  type ChangeEvent,
  type FormEvent,
  useCallback,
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
  deleteIssueVideoUpdate,
  finalizeIssueVideoUpdate,
  listMyVideoUpdates,
  listVideoUpdates,
  readVideoDimensions,
  uploadIssueVideoUpdate,
  type IssueVideoUpdate,
  type VideoDimensions,
} from "@/lib/crox-video-updates";
import { cn } from "@/lib/utils";

const allowedVideoTypes = ["video/mp4", "video/webm", "video/quicktime"];
const maxVideoSizeBytes = 10 * 1024 * 1024;
const uploadStatusPollIntervalMs = 4000;

export default function VideoUpdatesPage() {
  const { getToken } = useAuth();
  const { user: croxUser } = useCurrentCroxUser();
  const searchParams = useSearchParams();
  const issueFromQuery = searchParams.get("issue") ?? "";
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [updates, setUpdates] = useState<IssueVideoUpdate[]>([]);
  const [myUploads, setMyUploads] = useState<IssueVideoUpdate[]>([]);
  const [selectedIssueSlug, setSelectedIssueSlug] = useState("");
  const [title, setTitle] = useState("");
  const [caption, setCaption] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [dimensions, setDimensions] = useState<VideoDimensions | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploadPercent, setUploadPercent] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deletingVideoUpdateId, setDeletingVideoUpdateId] = useState<string | null>(null);
  const [isRefreshingUploads, setIsRefreshingUploads] = useState(false);
  const [lastUploadStatusCheckedAt, setLastUploadStatusCheckedAt] = useState<Date | null>(null);
  const [uploadRefreshError, setUploadRefreshError] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;

    async function load() {
      setIsLoading(true);
      setErrorMessage(null);
      try {
        const [issueRows, updatePage, myUploadPage] = await Promise.all([
          listPublicIssues(),
          listVideoUpdates({ limit: 30 }),
          listMyVideoUpdates(getToken, { limit: 8 }).catch(() => ({
            items: [],
            total: 0,
            limit: 8,
            offset: 0,
          })),
        ]);
        if (!alive) return;
        setIssues(issueRows);
        setUpdates(updatePage.items);
        setMyUploads(myUploadPage.items);
        setLastUploadStatusCheckedAt(new Date());
        setUploadRefreshError(null);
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
  }, [getToken, issueFromQuery]);

  const uploadableIssues = useMemo(
    () => filterIssuesForVideoUpload(croxUser, issues),
    [croxUser, issues],
  );
  const selectedIssue = useMemo(
    () => uploadableIssues.find((issue) => issue.slug === selectedIssueSlug) ?? null,
    [uploadableIssues, selectedIssueSlug],
  );
  const uploadRestriction = useMemo(
    () => getVideoUploadRestriction(croxUser),
    [croxUser],
  );
  const isUploadRestricted = uploadRestriction !== null;
  const hasUploadInProgress = useMemo(
    () => myUploads.some((upload) => isVideoUploadInProgress(upload.status)),
    [myUploads],
  );

  const refreshUploadStatus = useCallback(async () => {
    setIsRefreshingUploads(true);
    try {
      const [updatePage, myUploadPage] = await Promise.all([
        listVideoUpdates({ limit: 30 }),
        listMyVideoUpdates(getToken, { limit: 8 }),
      ]);
      setUpdates(updatePage.items);
      setMyUploads(myUploadPage.items);
      setLastUploadStatusCheckedAt(new Date());
      setUploadRefreshError(null);
    } catch (error) {
      setUploadRefreshError(
        error instanceof Error ? error.message : "Upload status could not be refreshed.",
      );
    } finally {
      setIsRefreshingUploads(false);
    }
  }, [getToken]);

  useEffect(() => {
    if (isLoading || !hasUploadInProgress) return;

    let isCancelled = false;
    const intervalId = window.setInterval(() => {
      if (isCancelled) return;
      void refreshUploadStatus();
    }, uploadStatusPollIntervalMs);

    return () => {
      isCancelled = true;
      window.clearInterval(intervalId);
    };
  }, [hasUploadInProgress, isLoading, refreshUploadStatus]);

  useEffect(() => {
    const frameId = window.requestAnimationFrame(() => {
      setSelectedIssueSlug((current) => {
        if (uploadableIssues.length === 0) return "";
        if (current && uploadableIssues.some((issue) => issue.slug === current)) {
          return current;
        }
        if (uploadableIssues.some((issue) => issue.slug === issueFromQuery)) {
          return issueFromQuery;
        }
        return uploadableIssues[0]?.slug || "";
      });
    });
    return () => window.cancelAnimationFrame(frameId);
  }, [issueFromQuery, uploadableIssues]);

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
      setErrorMessage("Video updates must be 10 MB or smaller.");
      return;
    }

    try {
      const nextDimensions = await readVideoDimensions(selectedFile);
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
      setErrorMessage("Choose a video before submitting.");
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
      await finalizeIssueVideoUpdate(
        uploaded.video_update_id,
        {
          title: title.trim(),
          caption: caption.trim(),
          video_width: uploaded.video_width,
          video_height: uploaded.video_height,
        },
        getToken,
      );
      const myUploadPage = await listMyVideoUpdates(getToken, { limit: 8 });
      setMyUploads(myUploadPage.items);
      setLastUploadStatusCheckedAt(new Date());
      setUploadRefreshError(null);
      setTitle("");
      setCaption("");
      setFile(null);
      setDimensions(null);
      setPreviewUrl((current) => {
        if (current) URL.revokeObjectURL(current);
        return null;
      });
      setUploadPercent(0);
      setStatusMessage("Video uploaded and queued for processing.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Video update could not be submitted.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function deleteOwnUpload(upload: IssueVideoUpdate) {
    const confirmed = window.confirm(
      "Delete this video update? It will be removed from Croxz and will no longer appear in Feed, Clips, or the issue room.",
    );
    if (!confirmed) return;

    setErrorMessage(null);
    setStatusMessage(null);
    setDeletingVideoUpdateId(upload.id);
    try {
      await deleteIssueVideoUpdate(upload.id, getToken);
      setMyUploads((current) => current.filter((item) => item.id !== upload.id));
      setUpdates((current) => current.filter((item) => item.id !== upload.id));
      setStatusMessage("Video update deleted.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Video update could not be deleted.",
      );
    } finally {
      setDeletingVideoUpdateId(null);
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
                Upload a short video update linked to an approved issue.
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
                disabled={
                  isSubmitting || isUploadRestricted || uploadableIssues.length === 0
                }
              >
                {uploadableIssues.length === 0 ? (
                  <option>No assigned issue rooms found</option>
                ) : null}
                {uploadableIssues.map((issue) => (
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
                Video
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
                    className="h-full w-full bg-black object-contain"
                  />
                ) : (
                  <div className="flex h-full flex-col items-center justify-center gap-2 px-4 text-center text-muted-foreground">
                    <Icon icon="material-symbols:smart-display-rounded" className="size-7 text-brand" aria-hidden="true" />
                    <p className="text-xs font-bold">Preview appears here</p>
                    <p className="text-[11px] leading-5">
                      Choose a short video. Landscape and square clips will be adjusted to vertical.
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
                disabled={
                  isSubmitting ||
                  isUploadRestricted ||
                  isLoading ||
                  uploadableIssues.length === 0
                }
              >
                <Icon icon="material-symbols:upload-rounded" className="size-4" aria-hidden="true" />
                {isSubmitting ? "Submitting" : "Submit video update"}
              </Button>
            </div>
          </form>
        </section>

        <section className="rounded-xl border border-border/30 bg-background p-4 dark:border-white/8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold">Your recent uploads</h2>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">
                Clips appear in Feed only after processing and safety checks.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {hasUploadInProgress ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-brand/10 px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-brand">
                  <Icon
                    icon="material-symbols:sync-rounded"
                    className={cn("size-3.5", isRefreshingUploads && "animate-spin")}
                    aria-hidden="true"
                  />
                  {isRefreshingUploads ? "Checking" : "Auto checking"}
                </span>
              ) : null}
              <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-muted-foreground">
                {myUploads.length} tracked
              </span>
            </div>
          </div>
          {hasUploadInProgress || lastUploadStatusCheckedAt || uploadRefreshError ? (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
              {lastUploadStatusCheckedAt ? (
                <span>
                  Last checked {formatUploadStatusCheckTime(lastUploadStatusCheckedAt)}
                </span>
              ) : null}
              {uploadRefreshError ? (
                <span className="text-destructive">
                  Status refresh failed. We will try again.
                </span>
              ) : null}
            </div>
          ) : null}

          {isLoading ? (
            <div className="mt-4 space-y-3">
              {Array.from({ length: 2 }).map((_, index) => (
                <div
                  key={index}
                  className="h-20 animate-pulse rounded-lg bg-muted/30"
                />
              ))}
            </div>
          ) : null}

          {!isLoading && myUploads.length === 0 ? (
            <div className="mt-4 rounded-lg bg-muted/20 px-3 py-4 text-sm text-muted-foreground">
              Your uploaded clips and review status will appear here.
            </div>
          ) : null}

          {!isLoading && myUploads.length > 0 ? (
            <div className="mt-4 space-y-3">
              {myUploads.map((upload) => {
                const statusMeta = getUploadStatusMeta(upload);
                const isPending =
                  upload.status === "uploading" ||
                  upload.status === "processing" ||
                  upload.status === "moderating";
                return (
                  <article
                    key={upload.id}
                    className="rounded-xl border border-border/30 bg-muted/10 p-3 dark:border-white/8"
                  >
                    {deletingVideoUpdateId === upload.id ? (
                      <div className="mb-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-bold text-destructive ring-1 ring-destructive/20">
                        Removing this clip from Croxz...
                      </div>
                    ) : null}
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={cn(
                              "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-black uppercase tracking-[0.12em]",
                              statusMeta.className,
                            )}
                          >
                            <Icon icon={statusMeta.icon} className="size-3.5" aria-hidden="true" />
                            {statusMeta.label}
                          </span>
                          <span className="text-xs font-semibold text-muted-foreground">
                            {formatDate(upload.created_at)}
                          </span>
                        </div>
                        <h3 className="mt-2 line-clamp-2 text-sm font-bold">
                          {upload.title || upload.video_file_name}
                        </h3>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
                          <span className="inline-flex items-center gap-1">
                            <Icon icon="material-symbols:location-on-outline-rounded" className="size-3.5" aria-hidden="true" />
                            {upload.issue_location}
                          </span>
                          <span aria-hidden="true">·</span>
                          <span className="truncate">{upload.issue_title}</span>
                        </div>
                      </div>
                      <div className="flex shrink-0 flex-wrap items-center gap-2">
                        <Button
                          size="sm"
                          variant="secondary"
                          className="h-8 rounded-lg px-2.5 text-xs"
                          asChild
                        >
                          <Link href={`/issues/${upload.issue_slug}`}>
                            <Icon icon="material-symbols:forum-rounded" className="size-3.5" aria-hidden="true" />
                            Room
                          </Link>
                        </Button>
                        {upload.status === "published" || upload.status === "approved" ? (
                          <Button
                            size="sm"
                            className="h-8 rounded-lg bg-brand px-2.5 text-xs text-primary-foreground hover:bg-brand/90"
                            asChild
                          >
                            <Link href={`/feed?clip=${upload.id}`}>
                              <Icon icon="material-symbols:play-circle-rounded" className="size-3.5" aria-hidden="true" />
                              Watch
                            </Link>
                          </Button>
                        ) : null}
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          className="h-8 rounded-lg px-2.5 text-xs text-destructive hover:bg-destructive/10 hover:text-destructive"
                          onClick={() => void deleteOwnUpload(upload)}
                          disabled={deletingVideoUpdateId === upload.id}
                        >
                          <Icon
                            icon="material-symbols:delete-outline-rounded"
                            className="size-3.5"
                            aria-hidden="true"
                          />
                          {deletingVideoUpdateId === upload.id ? "Deleting" : "Delete"}
                        </Button>
                      </div>
                    </div>

                    <div className="mt-3 rounded-lg bg-background/65 p-3 ring-1 ring-border/20 dark:ring-white/8">
                      <div className="flex items-start gap-2.5">
                        <span
                          className={cn(
                            "mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full",
                            statusMeta.className,
                          )}
                        >
                          <Icon icon={statusMeta.icon} className="size-4" aria-hidden="true" />
                        </span>
                        <div className="min-w-0">
                          <p className="text-sm font-bold">{statusMeta.heading}</p>
                          <p className="mt-1 text-xs leading-5 text-muted-foreground">
                            {statusMeta.description}
                          </p>
                          {upload.review_reason || upload.moderation_reason || upload.processing_error ? (
                            <p className="mt-2 line-clamp-2 text-xs font-semibold text-muted-foreground">
                              {upload.review_reason || upload.moderation_reason || upload.processing_error}
                            </p>
                          ) : null}
                        </div>
                      </div>
                      {isPending ? (
                        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
                          <div className="h-full w-2/3 animate-pulse rounded-full bg-brand" />
                        </div>
                      ) : null}
                    </div>
                  </article>
                );
              })}
            </div>
          ) : null}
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

function getUploadStatusMeta(upload: IssueVideoUpdate) {
  if (upload.status === "uploading") {
    return {
      label: "Uploading",
      heading: "Upload is not finished yet",
      icon: "material-symbols:cloud-upload-rounded",
      className: "bg-sky-500/10 text-sky-300",
      description: "Upload started. Finish the upload to begin processing.",
    };
  }
  if (upload.status === "processing") {
    return {
      label: "Processing",
      heading: "Preparing your clip",
      icon: "material-symbols:progress-activity-rounded",
      className: "bg-brand/10 text-brand",
      description: "We are converting the video and preparing the public version. It will appear after the safety checks pass.",
    };
  }
  if (upload.status === "moderating") {
    return {
      label: "Checking",
      heading: "Safety checks are running",
      icon: "material-symbols:shield-rounded",
      className: "bg-amber-500/10 text-amber-300",
      description: "Safety checks are running before this clip can be published.",
    };
  }
  if (upload.status === "review_required") {
    return {
      label: "Needs review",
      heading: "Moderator review needed",
      icon: "material-symbols:rate-review-rounded",
      className: "bg-amber-500/10 text-amber-300",
      description: "A moderator needs to review this clip before it appears publicly.",
    };
  }
  if (upload.status === "rejected") {
    return {
      label: "Rejected",
      heading: "Clip was not published",
      icon: "material-symbols:block-rounded",
      className: "bg-destructive/10 text-destructive",
      description: "This clip was not published. Check the reason below.",
    };
  }
  if (upload.status === "hidden") {
    return {
      label: "Hidden",
      heading: "Clip is hidden",
      icon: "material-symbols:visibility-off-rounded",
      className: "bg-destructive/10 text-destructive",
      description: "This clip is hidden from public view.",
    };
  }
  if (upload.status === "processing_failed") {
    return {
      label: "Failed",
      heading: "Clip preparation failed",
      icon: "material-symbols:error-rounded",
      className: "bg-destructive/10 text-destructive",
      description: "The clip could not be prepared. Check the reason below.",
    };
  }
  if (upload.status === "published" || upload.status === "approved") {
    return {
      label: "Published",
      heading: "Clip is public",
      icon: "material-symbols:check-circle-rounded",
      className: "bg-emerald-500/10 text-emerald-300",
      description: "This clip is public and can appear in Feed and Clips.",
    };
  }
  return {
    label: "Queued",
    heading: "Clip is queued",
    icon: "material-symbols:schedule-rounded",
    className: "bg-muted text-muted-foreground",
    description: "This clip is queued for the next step.",
  };
}

function filterIssuesForVideoUpload(user: CroxUser | null, issues: Issue[]) {
  if (!user) return [];
  const uploadableIssues = issues.filter((issue) => issue.clips_policy !== "disabled");
  if (user.platform_role === "admin") return uploadableIssues;

  if (user.platform_role === "moderator") {
    const assignments = (user.moderator_assignments ?? []).filter((assignment) =>
      assignment.allowed_actions.includes("create_issue_requests"),
    );
    if (assignments.length === 0) return [];

    return uploadableIssues.filter((issue) =>
        assignments.some((assignment) => {
          if (normalizeScopeText(assignment.state) !== normalizeScopeText(issue.state)) {
            return false;
          }
          if (
            assignment.district &&
            normalizeScopeText(assignment.district) !== normalizeScopeText(issue.district)
          ) {
            return false;
          }
          const topics = new Set(assignment.topics.map(normalizeScopeText).filter(Boolean));
          if (topics.size > 0 && !topics.has(normalizeScopeText(issue.topic))) {
            return false;
          }
          return true;
        }),
      );
  }

  const contributorIssues = uploadableIssues.filter(
    (issue) => issue.clips_policy === "approved_contributors",
  );
  const grants = (user.active_capability_grants ?? []).filter(
    (grant) => grant.capability === "issue_video:create",
  );
  if (grants.length === 0) {
    return user.active_capabilities?.includes("issue_video:create")
      ? contributorIssues
      : [];
  }
  return contributorIssues.filter((issue) =>
    grants.some((grant) => clipGrantMatchesIssue(grant, issue)),
  );
}

function clipGrantMatchesIssue(
  grant: NonNullable<CroxUser["active_capability_grants"]>[number],
  issue: Issue,
) {
  if (grant.scope_type === "global") return true;
  if (grant.scope_type === "state") {
    return normalizeScopeText(grant.state) === normalizeScopeText(issue.state);
  }
  if (grant.scope_type === "district") {
    return (
      normalizeScopeText(grant.state) === normalizeScopeText(issue.state) &&
      normalizeScopeText(grant.district) === normalizeScopeText(issue.district)
    );
  }
  return grant.issue_id === issue.id;
}

function getVideoUploadRestriction(user: CroxUser | null) {
  if (!user) return null;
  const canUploadByRole =
    user.platform_role === "admin" || user.platform_role === "moderator";
  const canUploadByGrant =
    user.active_capabilities?.includes("issue_video:create") ?? false;
  if (!canUploadByRole && !canUploadByGrant) {
    return {
      title: "Clip upload access required",
      message: "Clip uploads are limited during launch. Ask an admin for access.",
    };
  }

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

function normalizeScopeText(value: string | null | undefined) {
  return (value || "").trim().toLowerCase();
}

function formatBytes(bytes: number) {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${Math.round(bytes / (1024 * 1024))} MB`;
}

function isVideoUploadInProgress(status: IssueVideoUpdate["status"]) {
  return status === "uploading" || status === "processing" || status === "moderating";
}

function formatUploadStatusCheckTime(checkedAt: Date) {
  const elapsedSeconds = Math.max(
    0,
    Math.round((Date.now() - checkedAt.getTime()) / 1000),
  );
  if (elapsedSeconds < 5) return "just now";
  if (elapsedSeconds < 60) return `${elapsedSeconds}s ago`;
  const elapsedMinutes = Math.round(elapsedSeconds / 60);
  if (elapsedMinutes === 1) return "1 min ago";
  return `${elapsedMinutes} min ago`;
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
