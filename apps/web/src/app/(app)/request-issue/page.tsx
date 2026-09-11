"use client";

import { useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import {
  FormEvent,
  type Dispatch,
  type ReactNode,
  type Ref,
  type SetStateAction,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  IssueAttachmentControls,
  type SelectedIssueAttachment,
} from "@/components/app/issue-attachment-controls";
import { IssueBylineChoice } from "@/components/app/issue-byline-choice";
import {
  IssueLocationPicker,
  type IssueCoordinates,
} from "@/components/app/issue-location-picker";
import { IssueRequestPreviewCard } from "@/components/app/issue-request-preview-card";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createIssueRequest,
  listMyIssueRequests,
  uploadIssueRequestAttachment,
  type IssueRequest,
  type IssueRequestAttachmentUploadProgress,
} from "@/lib/crox-issue-requests";
import {
  issueScopeOptions,
  issueTopicOptions,
  normalizeCustomIssueTopic,
} from "@/lib/issue-taxonomy";
import { issueHelpOptions, toggleIssueHelpType } from "@/lib/issue-help";
import { can } from "@/lib/crox-permissions";
import { cn } from "@/lib/utils";

export default function RequestIssuePage() {
  const { getToken } = useAuth();
  const { user } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading } = useCurrentCroxUser();
  const titleInputRef = useRef<HTMLInputElement | null>(null);
  const locationSectionRef = useRef<HTMLElement | null>(null);
  const evidenceSectionRef = useRef<HTMLElement | null>(null);
  const reviewSectionRef = useRef<HTMLDivElement | null>(null);
  const [issueRequests, setIssueRequests] = useState<IssueRequest[]>([]);
  const [selectedTopic, setSelectedTopic] = useState(getInitialTopic);
  const [customTopic, setCustomTopic] = useState(getInitialCustomTopic);
  const [selectedScope, setSelectedScope] = useState("District");
  const [state, setState] = useState(croxUser?.state ?? "");
  const [district, setDistrict] = useState(croxUser?.district ?? "");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [location, setLocation] = useState("");
  const [coordinates, setCoordinates] = useState<IssueCoordinates | null>(null);
  const [evidenceNote, setEvidenceNote] = useState("");
  const [showCreatorName, setShowCreatorName] = useState(false);
  const [selectedHelpTypes, setSelectedHelpTypes] = useState<string[]>([]);
  const [attachments, setAttachments] = useState<SelectedIssueAttachment[]>([]);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionProgress, setSubmissionProgress] =
    useState<IssueSubmissionProgress | null>(null);
  const selectedTopicOption = issueTopicOptions.find(
    (option) => option.value === selectedTopic,
  );
  const selectedScopeOption = issueScopeOptions.find(
    (option) => option.label === selectedScope,
  );
  const imageEvidenceCount = attachments.filter((attachment) =>
    attachment.file.type.startsWith("image/"),
  ).length;
  const canCreateIssueRequest = can(croxUser, "issue_request:create");

  useEffect(() => {
    const searchParams = new URLSearchParams(window.location.search);
    const step = searchParams.get("step");
    window.requestAnimationFrame(() => {
      if (step === "location") {
        locationSectionRef.current?.scrollIntoView({ block: "center" });
        return;
      }

      if (step === "evidence") {
        evidenceSectionRef.current?.scrollIntoView({ block: "center" });
        return;
      }

      if (step === "review") {
        reviewSectionRef.current?.scrollIntoView({ block: "center" });
        return;
      }

      if (step === "describe") titleInputRef.current?.focus();
    });
  }, []);

  useEffect(() => {
    if (!croxUser) return;
    setState((current) => current || croxUser.state || "");
    setDistrict((current) => current || croxUser.district || "");
  }, [croxUser]);

  async function refreshMine() {
    try {
      setIssueRequests(await listMyIssueRequests(getToken));
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not load your issue requests.",
      );
    }
  }

  useEffect(() => {
    let isCancelled = false;

    async function loadMine() {
      try {
        const mine = await listMyIssueRequests(getToken);
        if (isCancelled) return;
        setIssueRequests(mine);
      } catch {
        if (isCancelled) return;
        setErrorMessage("Could not load your issue requests.");
      }
    }

    void loadMine();
    return () => {
      isCancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function submitRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!canCreateIssueRequest) {
      setErrorMessage(
        "Public issue requests are paused for launch. Please contribute to active issue rooms for now.",
      );
      return;
    }

    if (title.trim().length < 8) {
      setErrorMessage("Add a clearer issue title.");
      return;
    }

    if (description.trim().length < 20) {
      setErrorMessage("Add a few more facts for moderators.");
      return;
    }

    if (location.trim().length < 2) {
      setErrorMessage("Add the place name.");
      return;
    }

    if (!coordinates) {
      setErrorMessage("Choose the issue location on the map.");
      return;
    }

    if (state.trim().length < 2) {
      setErrorMessage("Add the state for this issue.");
      return;
    }

    if (state.trim().length < 2) {
      setErrorMessage("Add the state for this issue.");
      return;
    }

    const topicValue =
      selectedTopic === "other"
        ? normalizeCustomIssueTopic(customTopic)
        : selectedTopic;

    if (selectedTopic === "other" && topicValue.length < 2) {
      setErrorMessage("Name the category for this issue.");
      return;
    }

    if (imageEvidenceCount < 2) {
      setErrorMessage("Add at least two issue photos before submitting.");
      evidenceSectionRef.current?.scrollIntoView({ block: "center" });
      return;
    }

    const attachmentsToUpload = attachments;
    setIsSubmitting(true);
    setSubmissionProgress({ phase: "creating" });
    setAttachments((current) =>
      current.map((attachment) => ({
        ...attachment,
        uploadError: undefined,
        uploadPercent: 0,
        uploadStatus: "queued",
      })),
    );

    try {
      const createdRequest = await createIssueRequest(
        {
          title: title.trim(),
          description: description.trim(),
          topic: topicValue,
          scope: selectedScope,
          state: state.trim(),
          district: district.trim() || null,
          location: location.trim(),
          latitude: Number(coordinates.latitude.toFixed(6)),
          longitude: Number(coordinates.longitude.toFixed(6)),
          evidence_note: evidenceNote.trim(),
          show_creator_name: showCreatorName,
          requested_help_types: selectedHelpTypes,
        },
        getToken,
      );
      if (attachmentsToUpload.length > 0) {
        for (const [index, attachment] of attachmentsToUpload.entries()) {
          setAttachmentUploadState(setAttachments, attachment.id, {
            uploadPercent: 0,
            uploadStatus: "uploading",
          });
          try {
            await uploadIssueRequestAttachment(
              createdRequest.id,
              attachment.file,
              getToken,
              {
                fileIndex: index + 1,
                fileCount: attachmentsToUpload.length,
                onProgress: (progress) => {
                  setSubmissionProgress(progress);
                  setAttachmentUploadState(setAttachments, attachment.id, {
                    uploadPercent: progress.percent,
                    uploadStatus:
                      progress.phase === "saving" ? "saving" : "uploading",
                  });
                },
              },
            );
            setAttachmentUploadState(setAttachments, attachment.id, {
              uploadPercent: 100,
              uploadStatus: "uploaded",
            });
          } catch (uploadError) {
            setAttachmentUploadState(setAttachments, attachment.id, {
              uploadError:
                uploadError instanceof Error
                  ? uploadError.message
                  : "Upload failed.",
              uploadStatus: "failed",
            });
            throw uploadError;
          }
        }
      }
      setTitle("");
      setDescription("");
      setState(croxUser?.state ?? "");
      setDistrict(croxUser?.district ?? "");
      setLocation("");
      setCoordinates(null);
      setEvidenceNote("");
      setShowCreatorName(false);
      setSelectedHelpTypes([]);
      setAttachments([]);
      setCustomTopic("");
      setStatusMessage(
        createdRequest.status === "approved"
          ? "Issue room published."
          : attachmentsToUpload.length > 0
            ? "Submitted with evidence files for moderator review."
            : "Submitted for moderator review.",
      );
      await refreshMine();
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not submit this issue request.",
      );
    } finally {
      setIsSubmitting(false);
      setSubmissionProgress(null);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Request issue</p>
        <h1 className="mt-1 font-serif text-2xl font-semibold">Start with facts, not noise.</h1>
      </header>

      {!isCroxUserLoading && !canCreateIssueRequest ? (
        <section className="px-4 py-5">
          <div className="rounded-xl bg-muted/20 p-5 ring-1 ring-border/20 dark:ring-white/8">
            <div className="flex items-start gap-3">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:lock-clock-rounded" className="size-5" aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-sm font-bold">Issue requests are paused for launch.</h2>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  Croxz is currently using moderator-created issue rooms so the first
                  public rooms stay focused and verified. You can still support,
                  comment, add evidence, and upload clips inside active rooms.
                </p>
                <Button size="sm" className="mt-4 bg-brand text-primary-foreground hover:bg-brand/90" asChild>
                  <Link href="/rooms">Browse issue rooms</Link>
                </Button>
              </div>
            </div>
          </div>
        </section>
      ) : null}

      {canCreateIssueRequest ? (
      <form className="space-y-5 px-4 py-5" onSubmit={submitRequest}>
        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <h2 className="text-sm font-bold">What should moderators review?</h2>
          <div className="mt-4 space-y-4">
            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">Issue title</span>
              <input
                ref={titleInputRef}
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Example: Waterlogging outside Hatigaon market"
                className="h-12 w-full rounded-lg bg-background px-4 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">Facts for review</span>
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={5}
                placeholder="Explain who is affected, where it is happening, when it started, what proof exists, and why it needs public review."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
          </div>
        </section>

        <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          <Panel title="Topic">
            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Select issue topic
              </span>
              <select
                value={selectedTopic}
                onChange={(event) => setSelectedTopic(event.target.value)}
                className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {issueTopicOptions.map((type) => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
              <span className="block text-[11px] leading-4 text-muted-foreground">
                {selectedTopicOption?.hint}
              </span>
            </label>
          </Panel>

          {selectedTopic === "other" ? (
            <Panel title="Custom category">
              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Category name
                </span>
                <input
                  value={customTopic}
                  onChange={(event) => setCustomTopic(event.target.value)}
                  placeholder="Example: electricity, housing, public transport"
                  className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            </Panel>
          ) : null}

          <Panel title="Scope">
            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Select public reach
              </span>
              <select
                value={selectedScope}
                onChange={(event) => setSelectedScope(event.target.value)}
                className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {issueScopeOptions.map((scope) => (
                  <option key={scope.label} value={scope.label}>
                    {scope.label}
                  </option>
                ))}
              </select>
              <span className="block text-[11px] leading-4 text-muted-foreground">
                {selectedScopeOption?.hint}
              </span>
            </label>
          </Panel>
        </section>

        <Panel title="Help needed">
          <div className="grid gap-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold text-muted-foreground">
                Select any support this issue may need after moderation.
              </p>
              <span className="rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                Hidden until approved
              </span>
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {issueHelpOptions.map((option) => {
                const isSelected = selectedHelpTypes.includes(option.value);
                return (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() =>
                      setSelectedHelpTypes((current) =>
                        toggleIssueHelpType(current, option.value),
                      )
                    }
                    className={cn(
                      "rounded-lg px-3 py-2 text-left ring-1 transition",
                      isSelected
                        ? "bg-brand/12 text-brand ring-brand/35"
                        : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                    )}
                  >
                    <span className="block text-xs font-black text-foreground">
                      {option.label}
                    </span>
                    <span className="mt-1 block text-[11px] leading-4">
                      {option.hint}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </Panel>

        <section className="grid gap-4">
          <Panel title="Location" ref={locationSectionRef}>
            <div className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="block space-y-1.5">
                  <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    State
                  </span>
                  <input
                    value={state}
                    onChange={(event) => setState(event.target.value)}
                    placeholder="Assam"
                    className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                  />
                </label>
                <label className="block space-y-1.5">
                  <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    District
                  </span>
                  <input
                    value={district}
                    onChange={(event) => setDistrict(event.target.value)}
                    placeholder="Barpeta"
                    className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                  />
                </label>
              </div>
              <label className="block space-y-2">
                <span className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
                  Place name
                </span>
                <input
                  value={location}
                  onChange={(event) => setLocation(event.target.value)}
                  placeholder="Neighbourhood, town, district"
                  className="h-12 w-full rounded-lg bg-background px-4 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
              <IssueLocationPicker
                value={coordinates}
                onChange={setCoordinates}
              />
            </div>
          </Panel>

          <Panel title="Evidence" ref={evidenceSectionRef}>
            <label className="block space-y-2">
              <span className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                <Icon icon="material-symbols:image-search-rounded" className="size-3.5 text-brand" aria-hidden="true" />
                Evidence note
              </span>
              <textarea
                value={evidenceNote}
                onChange={(event) => setEvidenceNote(event.target.value)}
                rows={4}
                placeholder="Add links, document names, photo details, or where evidence can be verified."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
            <IssueAttachmentControls
              disabled={isSubmitting}
              files={attachments}
              onFilesChange={setAttachments}
            />
            {submissionProgress ? (
              <p className="mt-3 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
                {submissionProgressDetail(submissionProgress)}
              </p>
            ) : null}
            <p
              className={cn(
                "mt-3 rounded-lg px-3 py-2 text-xs font-semibold",
                imageEvidenceCount >= 2
                  ? "bg-brand/10 text-brand"
                  : "bg-background text-muted-foreground ring-1 ring-border/20",
              )}
            >
              {imageEvidenceCount}/2 required issue photos added. Other evidence files
              are optional.
            </p>
          </Panel>
        </section>

        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <IssueBylineChoice
            showCreatorName={showCreatorName}
            userName={user?.fullName ?? user?.firstName ?? "your name"}
            onChange={setShowCreatorName}
          />
        </section>

        <Panel title="Public preview">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-semibold text-muted-foreground">
              Review how the issue card will look after moderator approval.
            </p>
            <span className="rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              Not public yet
            </span>
          </div>
          <IssueRequestPreviewCard
            attachments={attachments}
            creatorImageUrl={user?.imageUrl}
            creatorName={user?.fullName ?? user?.firstName ?? "Croxz user"}
            description={description}
            location={location}
            scope={selectedScope}
            showCreatorName={showCreatorName}
            title={title}
            topicLabel={
              selectedTopic === "other"
                ? customTopic.trim() || "Custom category"
                : selectedTopicOption?.label ?? selectedTopic
            }
          />
        </Panel>

        <section className="rounded-xl bg-brand/10 p-4 ring-1 ring-brand/15">
          <div className="flex items-start gap-3">
            <Icon icon="material-symbols:verified-user-rounded" className="mt-0.5 size-5 shrink-0 text-brand" aria-hidden="true" />
            <p className="text-sm leading-6 text-muted-foreground">
              Requests are not public immediately. Moderators check duplicate rooms, evidence quality, scope, public value, and fake-issue challenges before approval.
            </p>
          </div>
        </section>

        <div ref={reviewSectionRef} className="space-y-3">
          {errorMessage ? (
            <p className="rounded-2xl bg-destructive/10 px-4 py-3 text-sm font-semibold text-destructive">
              {errorMessage}
            </p>
          ) : null}
          {statusMessage ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-brand/10 px-4 py-3 text-sm font-semibold text-brand">
              <span>{statusMessage}</span>
              <Link href="/requests" className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs hover:bg-brand/10">
                Track request
                <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
              </Link>
            </div>
          ) : null}

          <Button
            className="w-full bg-brand text-primary-foreground hover:bg-brand/90"
            disabled={isSubmitting}
          >
            {submissionProgress
              ? submissionProgressLabel(submissionProgress)
              : isSubmitting
                ? "Submitting..."
                : "Submit for review"}
            <Icon icon="material-symbols:send-rounded" className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </form>
      ) : null}

      <section className="space-y-3 px-4 pb-28">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-sm font-bold">My requests</h2>
          <Link href="/requests" className="text-xs font-bold text-brand hover:underline">
            View tracker
          </Link>
        </div>
        {issueRequests.length === 0 ? (
            <p className="rounded-xl bg-muted/20 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            Your submitted requests will appear here.
          </p>
        ) : (
          issueRequests.map((request) => (
            <article
              key={request.id}
              className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-black">{request.title}</h3>
                <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[10px] font-black uppercase tracking-[0.12em] text-brand">
                  {request.status}
                </span>
              </div>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                {request.description}
              </p>
              {request.review_reason ? (
                <p className="mt-3 rounded-2xl bg-background/70 p-3 text-xs font-semibold text-muted-foreground">
                  Decision reason: {request.review_reason}
                </p>
              ) : null}
            </article>
          ))
        )}
      </section>
    </>
  );
}

function getInitialTopic() {
  if (typeof window === "undefined") return "education";

  const topic = new URLSearchParams(window.location.search).get("topic");
  if (!topic) return "education";

  const normalized = topic.trim().toLowerCase();
  const knownTopic = issueTopicOptions.find(
    (option) =>
      option.value === normalized || option.label.toLowerCase() === normalized,
  );

  return knownTopic?.value ?? "other";
}

function getInitialCustomTopic() {
  if (typeof window === "undefined") return "";

  const topic = new URLSearchParams(window.location.search).get("topic");
  if (!topic) return "";

  return getInitialTopic() === "other" ? topic : "";
}

const Panel = ({
  title,
  children,
  ref,
}: {
  title: string;
  children: ReactNode;
  ref?: Ref<HTMLElement>;
}) => {
  return (
    <section ref={ref} className="rounded-xl bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <h2 className="mb-3 text-xs font-bold">{title}</h2>
      {children}
    </section>
  );
};

type IssueSubmissionProgress =
  | { phase: "creating" }
  | IssueRequestAttachmentUploadProgress;

function setAttachmentUploadState(
  setAttachments: Dispatch<SetStateAction<SelectedIssueAttachment[]>>,
  attachmentId: string,
  updates: Partial<SelectedIssueAttachment>,
) {
  setAttachments((current) =>
    current.map((attachment) =>
      attachment.id === attachmentId ? { ...attachment, ...updates } : attachment,
    ),
  );
}

function submissionProgressLabel(progress: IssueSubmissionProgress) {
  if (progress.phase === "creating") return "Creating request";
  return `Uploading ${progress.fileIndex}/${progress.fileCount}`;
}

function submissionProgressDetail(progress: IssueSubmissionProgress) {
  if (progress.phase === "creating") {
    return "Creating the request before evidence files are attached.";
  }

  const phaseLabel =
    progress.phase === "fallback"
      ? "Uploading through backend fallback"
      : progress.phase === "saving"
        ? "Saving evidence record"
        : "Uploading evidence";

  return `${phaseLabel}: ${progress.fileName} (${progress.percent}%)`;
}
