"use client";

import { useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import {
  type Dispatch,
  FormEvent,
  type SetStateAction,
  useEffect,
  useState,
} from "react";

import {
  IssueAttachmentControls,
  type SelectedIssueAttachment,
} from "@/components/app/issue-attachment-controls";
import { IssueBylineChoice } from "@/components/app/issue-byline-choice";
import { OptionInfoModalButton } from "@/components/app/option-info-list";
import { IssueRequestPreviewDialog } from "@/components/app/issue-request-preview-dialog";
import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createIssueRequest,
  uploadIssueRequestAttachment,
  type IssueRequestAttachmentUploadProgress,
} from "@/lib/crox-issue-requests";
import {
  can,
  isCroxAccountRestricted,
  type CroxUser,
} from "@/lib/crox-permissions";
import { indianStateOptions } from "@/lib/india-states";
import {
  issueScopeOptions,
  issueTopicOptions,
  normalizeCustomIssueTopic,
} from "@/lib/issue-taxonomy";
import {
  defaultIssuePolicies,
  defaultRoomIntentForType,
  issueOwnershipOptions,
  issueTypeLabel,
  issueTypeOptions,
  roomIntentLabel,
  roomIntentOptions,
  roomTypeLabel,
  roomTypeNeedsIssueFrame,
  roomTypeOptions,
  type IssueOwnershipMode,
  type IssueType,
  type IssueUrgencyLevel,
  type RoomIntent,
  type RoomType,
  urgencyLabel,
  urgencyOptions,
} from "@/lib/issue-brief";
import { issueHelpOptions, toggleIssueHelpType } from "@/lib/issue-help";
import { cn } from "@/lib/utils";

type IssueCoordinates = {
  latitude: number;
  longitude: number;
};

export function FeedComposer() {
  const { getToken, isSignedIn } = useAuth();
  const { user } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading } = useCurrentCroxUser();
  const canCreateIssueRequest = can(croxUser, "issue_request:create");
  const restrictionMessage = getRestrictionMessage(croxUser);
  const requestUnavailableMessage = isCroxUserLoading
    ? "Checking room request access."
    : restrictionMessage;
  const [ownershipMode, setOwnershipMode] =
    useState<IssueOwnershipMode>("public_issue");
  const [roomType, setRoomType] = useState<RoomType>("issue");
  const [roomIntent, setRoomIntent] = useState<RoomIntent>("action_needed");
  const [selectedTopic, setSelectedTopic] = useState("education");
  const [customTopic, setCustomTopic] = useState("");
  const [selectedScope, setSelectedScope] = useState("District");
  const [issueType, setIssueType] = useState<IssueType | "">("");
  const [shortSummary, setShortSummary] = useState("");
  const [urgencyLevel, setUrgencyLevel] = useState<IssueUrgencyLevel | "">("");
  const [whyNow, setWhyNow] = useState("");
  const [publicInterestReason, setPublicInterestReason] = useState("");
  const [state, setState] = useState(croxUser?.state ?? "");
  const [district, setDistrict] = useState(croxUser?.district ?? "");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [location, setLocation] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [evidenceNote, setEvidenceNote] = useState("");
  const [showCreatorName, setShowCreatorName] = useState(false);
  const [selectedHelpTypes, setSelectedHelpTypes] = useState<string[]>([]);
  const [attachments, setAttachments] = useState<SelectedIssueAttachment[]>([]);
  const [isExpanded, setIsExpanded] = useState(false);
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionProgress, setSubmissionProgress] =
    useState<IssueSubmissionProgress | null>(null);
  const selectedTopicOption = issueTopicOptions.find(
    (option) => option.value === selectedTopic,
  );
  const selectedScopeOption = issueScopeOptions.find(
    (option) => option.label === selectedScope,
  );
  const coordinates = parseCoordinatePair(latitude, longitude);
  const imageEvidenceCount = attachments.filter((attachment) =>
    attachment.file.type.startsWith("image/"),
  ).length;
  const selectedRoomTypeOption = roomTypeOptions.find(
    (option) => option.value === roomType,
  );
  const selectedRoomIntentOption = roomIntentOptions.find(
    (option) => option.value === roomIntent,
  );

  function handleRoomTypeChange(nextRoomType: RoomType) {
    setRoomType(nextRoomType);
    setRoomIntent(defaultRoomIntentForType(nextRoomType));
    if (nextRoomType === "personal_case") {
      setOwnershipMode("personal_issue");
      setShowCreatorName(false);
      return;
    }
    if (ownershipMode === "personal_issue") {
      setOwnershipMode("public_issue");
    }
  }

  useEffect(() => {
    if (!croxUser) return;
    const frameId = window.requestAnimationFrame(() => {
      setState((current) => current || croxUser.state || "");
      setDistrict((current) => current || croxUser.district || "");
    });
    return () => window.cancelAnimationFrame(frameId);
  }, [croxUser]);

  async function submitRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    if (!isSignedIn) {
      setErrorMessage("Sign in to request a room.");
      return;
    }

    if (!canCreateIssueRequest) {
      setErrorMessage(requestUnavailableMessage);
      return;
    }

    if (title.trim().length < 12) {
      setErrorMessage("Add a clearer room title with at least 12 characters.");
      return;
    }

    if (roomTypeNeedsIssueFrame(roomType) && !issueType) {
      setErrorMessage("Select the issue type.");
      return;
    }

    if (shortSummary.trim().length < 30 || shortSummary.trim().length > 220) {
      setErrorMessage("Add a public summary between 30 and 220 characters.");
      return;
    }

    if (description.trim().length < 80) {
      setErrorMessage("Add detailed room context with at least 80 characters.");
      return;
    }

    if (!urgencyLevel) {
      setErrorMessage("Select the urgency level.");
      return;
    }

    if (whyNow.trim().length < 30) {
      setErrorMessage("Explain why this room should be opened now.");
      return;
    }

    if (publicInterestReason.trim().length < 30) {
      setErrorMessage("Explain why this room matters publicly.");
      return;
    }

    if (state.trim().length < 2) {
      setErrorMessage("Add the state for this room.");
      return;
    }

    if (location.trim().length < 2) {
      setErrorMessage("Add the place name.");
      return;
    }

    if (!coordinates) {
      setErrorMessage("Add latitude and longitude for the room location.");
      return;
    }

    const topicValue =
      selectedTopic === "other"
        ? normalizeCustomIssueTopic(customTopic)
        : selectedTopic;

    if (selectedTopic === "other" && topicValue.length < 2) {
      setErrorMessage("Name the category for this room.");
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
      const defaultRoomPolicies = defaultIssuePolicies(ownershipMode);
      const createdRequest = await createIssueRequest(
        {
          title: title.trim(),
          description: description.trim(),
          topic: topicValue,
          room_type: roomType,
          room_intent: roomIntent,
          issue_type: issueType || null,
          short_summary: shortSummary.trim(),
          urgency_level: urgencyLevel,
          why_now: whyNow.trim(),
          public_interest_reason: publicInterestReason.trim(),
          ownership_mode: ownershipMode,
          comments_policy: defaultRoomPolicies.comments_policy,
          evidence_policy: defaultRoomPolicies.evidence_policy,
          clips_policy: defaultRoomPolicies.clips_policy,
          creator_identity_policy: showCreatorName
            ? "show_creator"
            : defaultRoomPolicies.creator_identity_policy,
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
      setIssueType("");
      setOwnershipMode("public_issue");
      setRoomType("issue");
      setRoomIntent("action_needed");
      setShortSummary("");
      setUrgencyLevel("");
      setWhyNow("");
      setPublicInterestReason("");
      setState(croxUser?.state ?? "");
      setDistrict(croxUser?.district ?? "");
      setLocation("");
      setLatitude("");
      setLongitude("");
      setEvidenceNote("");
      setCustomTopic("");
      setShowCreatorName(false);
      setSelectedHelpTypes([]);
      setAttachments([]);
      setIsExpanded(false);
      setStatusMessage(
        attachmentsToUpload.length > 0
          ? "Room request and evidence files submitted for review."
          : "Room request submitted for review.",
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not submit this room request.",
      );
    } finally {
      setIsSubmitting(false);
      setSubmissionProgress(null);
    }
  }

  return (
    <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
      {!isExpanded ? (
        <div className="rounded-xl bg-muted/10 px-3 py-2.5 ring-1 ring-border/20 dark:ring-white/8 sm:px-4">
          <div className="flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex min-w-0 flex-1 items-center gap-2.5">
              <UserAvatar
                imageUrl={user?.imageUrl}
                name={user?.fullName ?? user?.firstName ?? "Croxz user"}
                size="md"
              />
              <button
                type="button"
                onClick={() => {
                  if (!canCreateIssueRequest) {
                    setErrorMessage(requestUnavailableMessage);
                    return;
                  }
                  setIsExpanded(true);
                }}
                className={cn(
                  "min-h-10 min-w-0 flex-1 rounded-lg bg-background/70 px-3 text-left text-xs font-semibold text-muted-foreground ring-1 ring-border/20 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                  !canCreateIssueRequest
                    ? "cursor-not-allowed opacity-70"
                    : "hover:bg-background hover:text-foreground",
                )}
              >
                {canCreateIssueRequest
                  ? "Request a room for moderator review"
                  : requestUnavailableMessage}
              </button>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <Button
                type="button"
                size="sm"
                className={cn(
                  "h-8 rounded-lg px-2.5 text-[11px] font-black",
                  !canCreateIssueRequest
                    ? "bg-muted text-muted-foreground hover:bg-muted"
                    : "bg-brand text-primary-foreground hover:bg-brand/90",
                )}
                aria-disabled={!canCreateIssueRequest}
                onClick={() => {
                  if (!canCreateIssueRequest) {
                    setErrorMessage(requestUnavailableMessage);
                    return;
                  }
                  setIsExpanded(true);
                }}
              >
                <Icon
                  icon={
                    canCreateIssueRequest
                      ? "material-symbols:add-rounded"
                      : "material-symbols:lock-clock-rounded"
                  }
                  className="size-3.5"
                  aria-hidden="true"
                />
                {canCreateIssueRequest ? "Request" : "Locked"}
              </Button>
              {!canCreateIssueRequest ? (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  disabled
                  className="h-8 rounded-lg px-2.5 text-[11px] font-black"
                >
                  Full page
                </Button>
              ) : (
                <Button
                  type="button"
                  size="sm"
                  variant="ghost"
                  className="h-8 rounded-lg px-2.5 text-[11px] font-black text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                  asChild
                >
                  <Link href="/request-issue">Full page</Link>
                </Button>
              )}
            </div>
          </div>
          {errorMessage ? (
            <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
              {errorMessage}
            </p>
          ) : null}
          {statusMessage ? (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
              <span>{statusMessage}</span>
              <Link href="/requests" className="inline-flex items-center gap-1 rounded-lg px-2 py-1 hover:bg-brand/10">
                Track it
                <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
              </Link>
            </div>
          ) : null}
        </div>
      ) : (
      <form
        onSubmit={submitRequest}
        className="rounded-xl bg-muted/14 p-3 ring-1 ring-border/25 dark:ring-white/8 sm:p-4"
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2">
            <UserAvatar
              imageUrl={user?.imageUrl}
              name={user?.fullName ?? user?.firstName ?? "Croxz user"}
              size="md"
            />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">Request a room</p>
              <p className="text-xs font-medium text-muted-foreground">
                Add the facts moderators need before it becomes a public room.
              </p>
            </div>
          </div>
          <Button
            type="submit"
            size="sm"
            className="h-9 bg-brand px-3 text-xs text-primary-foreground hover:bg-brand/90"
            disabled={isSubmitting || !canCreateIssueRequest}
          >
            <Icon icon="material-symbols:send-rounded" className="size-3.5" aria-hidden="true" />
            {submissionProgress
              ? submissionProgressLabel(submissionProgress)
              : isSubmitting
                ? "Submitting"
                : "Submit for review"}
          </Button>
        </div>

        {errorMessage ? (
          <p className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
            {errorMessage}
          </p>
        ) : null}

        <div className="mt-4 grid gap-3 rounded-xl bg-background/55 p-3 ring-1 ring-border/20 dark:ring-white/8 sm:grid-cols-2">
          <div className="flex items-center justify-between gap-3 sm:col-span-2">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Room setup
            </p>
            <OptionInfoModalButton
              activeValue={roomType}
              label="Explain room types"
              options={roomTypeOptions}
            />
          </div>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Room type
            </span>
            <select
              value={roomType}
              onChange={(event) =>
                handleRoomTypeChange(event.target.value as RoomType)
              }
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
            >
              {roomTypeOptions.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
            <span className="text-[11px] leading-4 text-muted-foreground">
              {selectedRoomTypeOption?.hint}
            </span>
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Room intent
            </span>
            <select
              value={roomIntent}
              onChange={(event) => setRoomIntent(event.target.value as RoomIntent)}
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
            >
              {roomIntentOptions.map((intent) => (
                <option key={intent.value} value={intent.value}>
                  {intent.label}
                </option>
              ))}
            </select>
            <span className="text-[11px] leading-4 text-muted-foreground">
              {selectedRoomIntentOption?.hint}
            </span>
          </label>
        </div>

        <div className="mt-4 grid gap-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Room ownership
            </span>
            <span className="text-[11px] font-medium text-muted-foreground">
              Choose before writing the brief.
            </span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {issueOwnershipOptions.map((option) => {
              const isSelected = ownershipMode === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setOwnershipMode(option.value);
                    setShowCreatorName(false);
                  }}
                  className={cn(
                    "rounded-lg px-3 py-2.5 text-left ring-1 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                    isSelected
                      ? "bg-brand/10 text-foreground ring-brand/35"
                      : "bg-background/70 text-muted-foreground ring-border/25 hover:text-foreground",
                  )}
                  aria-pressed={isSelected}
                >
                  <span className="flex items-center gap-2 text-xs font-black">
                    <Icon
                      icon={
                        option.value === "public_issue"
                          ? "material-symbols:public-rounded"
                          : "material-symbols:person-shield-rounded"
                      }
                      className="size-3.5 text-brand"
                      aria-hidden="true"
                    />
                    {option.value === "public_issue" ? "Public issue" : "Personal issue"}
                  </span>
                  <span className="mt-1 block text-[11px] leading-4">
                    {option.value === "public_issue"
                      ? "Public room can continue after approval."
                      : "Owner-sensitive case with restricted contributions."}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="mt-4 grid gap-3">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Room title
            </span>
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Example: Waterlogging outside Hatigaon market"
              className="h-11 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Short public summary
            </span>
            <textarea
              value={shortSummary}
              onChange={(event) => setShortSummary(event.target.value)}
              rows={2}
              placeholder="One public-facing summary that can appear in the feed."
              className="w-full resize-none rounded-lg bg-background/82 px-3 py-2.5 text-sm leading-5 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>

          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Detailed room context
            </span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              rows={4}
              placeholder="What happened, where it is happening, why it matters publicly, and what proof exists?"
              className="w-full resize-none rounded-lg bg-background/82 px-3 py-2.5 text-sm leading-5 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              {roomTypeNeedsIssueFrame(roomType) ? "Issue type" : "Public-interest frame"}
            </span>
            <select
              value={issueType}
              onChange={(event) => setIssueType(event.target.value as IssueType)}
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
            >
              <option value="">
                {roomTypeNeedsIssueFrame(roomType)
                  ? "Select issue type"
                  : "Optional frame"}
              </option>
              {issueTypeOptions.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </label>

          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Urgency
            </span>
            <select
              value={urgencyLevel}
              onChange={(event) =>
                setUrgencyLevel(event.target.value as IssueUrgencyLevel)
              }
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
            >
              <option value="">Select urgency</option>
              {urgencyOptions.map((urgency) => (
                <option key={urgency.value} value={urgency.value}>
                  {urgency.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Why now?
            </span>
            <textarea
              value={whyNow}
              onChange={(event) => setWhyNow(event.target.value)}
              rows={3}
              placeholder="What changed, what deadline exists, or what harm is ongoing?"
              className="w-full resize-none rounded-lg bg-background/82 px-3 py-2.5 text-sm leading-5 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Public-interest reason
            </span>
            <textarea
              value={publicInterestReason}
              onChange={(event) => setPublicInterestReason(event.target.value)}
              rows={3}
              placeholder="Why is this bigger than a private complaint?"
              className="w-full resize-none rounded-lg bg-background/82 px-3 py-2.5 text-sm leading-5 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Place
            </span>
            <input
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              placeholder="Neighbourhood, town, district"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Latitude
            </span>
            <input
              inputMode="decimal"
              value={latitude}
              onChange={(event) => setLatitude(event.target.value)}
              placeholder="26.2006"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Longitude
            </span>
            <input
              inputMode="decimal"
              value={longitude}
              onChange={(event) => setLongitude(event.target.value)}
              placeholder="91.5937"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <p className="self-end rounded-lg bg-background/55 px-3 py-2 text-[11px] leading-4 text-muted-foreground ring-1 ring-border/20">
            Add approximate coordinates. The full request page can be used when a
            precise map pin is needed.
          </p>
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              State
            </span>
            <select
              value={state}
              onChange={(event) => setState(event.target.value)}
              className="h-10 w-full cursor-pointer rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
            >
              <option value="">Select state</option>
              {state &&
              !indianStateOptions.includes(
                state as (typeof indianStateOptions)[number],
              ) ? (
                <option value={state}>{state}</option>
              ) : null}
              {indianStateOptions.map((stateOption) => (
                <option key={stateOption} value={stateOption}>
                  {stateOption}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              District
            </span>
            <input
              value={district}
              onChange={(event) => setDistrict(event.target.value)}
              placeholder="Barpeta"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <div className="mt-4 grid gap-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Category
            </span>
            <span className="text-[11px] font-medium text-muted-foreground">
              Use Other if it does not fit.
            </span>
          </div>
          <select
            value={selectedTopic}
            onChange={(event) => setSelectedTopic(event.target.value)}
            className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
          >
            {issueTopicOptions.map((topic) => (
              <option key={topic.value} value={topic.value}>
                {topic.label}
              </option>
            ))}
          </select>
          <span className="text-[11px] leading-4 text-muted-foreground">
            {selectedTopicOption?.hint}
          </span>
        </div>

        {selectedTopic === "other" ? (
          <label className="mt-3 grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Category name
            </span>
            <input
              value={customTopic}
              onChange={(event) => setCustomTopic(event.target.value)}
              placeholder="Example: electricity, housing, public transport"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        ) : null}

        <div className="mt-4 grid gap-2">
          <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Scope
          </span>
          <select
            value={selectedScope}
            onChange={(event) => setSelectedScope(event.target.value)}
            className="h-10 w-full rounded-lg bg-background/82 px-3 text-xs font-semibold outline-none ring-1 ring-border/30 transition focus-visible:ring-2 focus-visible:ring-brand"
          >
            {issueScopeOptions.map((scope) => (
              <option key={scope.label} value={scope.label}>
                {scope.label}
              </option>
            ))}
          </select>
          <span className="text-[11px] leading-4 text-muted-foreground">
            {selectedScopeOption?.hint}
          </span>
        </div>

        <div className="mt-4 grid gap-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Help needed
            </span>
            <span className="text-[11px] font-medium text-muted-foreground">
              Reviewed before public.
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {issueHelpOptions.slice(0, 5).map((option) => {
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
                    "rounded-lg px-2.5 py-1.5 text-xs font-bold ring-1 transition",
                    isSelected
                      ? "bg-brand text-primary-foreground ring-brand"
                      : "bg-background/70 text-muted-foreground ring-border/25 hover:text-foreground",
                  )}
                >
                  {option.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="mt-4 grid gap-1.5">
          <label className="grid gap-1.5">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Evidence note or source link
            </span>
            <input
              value={evidenceNote}
              onChange={(event) => setEvidenceNote(event.target.value)}
              placeholder="Photo details, document name, news link, RTI, order, or public source"
              className="h-10 w-full rounded-lg bg-background/82 px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </div>

        <IssueAttachmentControls
          compact
          disabled={isSubmitting}
          files={attachments}
          onFilesChange={setAttachments}
        />
        {submissionProgress ? (
          <p className="mt-2 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
            {submissionProgressDetail(submissionProgress)}
          </p>
        ) : null}
        <p
          className={cn(
            "mt-2 text-xs font-semibold",
            imageEvidenceCount > 0 ? "text-brand" : "text-muted-foreground",
          )}
        >
          {imageEvidenceCount} issue photo{imageEvidenceCount === 1 ? "" : "s"} added.
          Evidence can be attached now or added after the room exists.
        </p>

        <div className="mt-4">
          <IssueBylineChoice
            showCreatorName={showCreatorName}
            userName={user?.fullName ?? user?.firstName ?? "your name"}
            onChange={setShowCreatorName}
          />
        </div>

        <div className="mt-4 rounded-lg bg-muted/20 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Public preview
              </p>
              <p className="mt-1 text-[11px] font-medium text-muted-foreground">
                Shown only after moderator approval.
              </p>
            </div>
            <Button
              type="button"
              variant="secondary"
              size="sm"
              className="shrink-0"
              onClick={() => setIsPreviewOpen(true)}
            >
              <Icon icon="material-symbols:visibility-rounded" className="size-4" aria-hidden="true" />
              Preview
            </Button>
          </div>
        </div>

        {statusMessage ? (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg bg-brand/10 px-3 py-2 text-xs font-semibold text-brand">
            <span>{statusMessage}</span>
            <Link href="/requests" className="inline-flex items-center gap-1 rounded-lg px-2 py-1 hover:bg-brand/10">
              Track it
              <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
            </Link>
          </div>
        ) : null}

        <div className="mt-3 flex justify-end">
          <button
            type="button"
            onClick={() => {
              setIsExpanded(false);
              setErrorMessage(null);
            }}
            className="mr-auto inline-flex items-center gap-1.5 text-xs font-bold text-muted-foreground transition hover:text-foreground"
          >
            Keep compact
          </button>
          <Link
            href="/request-issue"
            className="inline-flex items-center gap-1.5 text-xs font-bold text-muted-foreground transition hover:text-brand"
          >
            Open full request page
            <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
          </Link>
        </div>
      </form>
      )}
      <IssueRequestPreviewDialog
        isOpen={isPreviewOpen}
        onClose={() => setIsPreviewOpen(false)}
        preview={{
          attachments,
          creatorImageUrl: user?.imageUrl,
          creatorName: user?.fullName ?? user?.firstName ?? "Croxz user",
          description,
          issueTypeLabel: issueTypeLabel(issueType),
          location,
          roomIntentLabel: roomIntentLabel(roomIntent),
          roomTypeLabel: roomTypeLabel(roomType),
          scope: selectedScope,
          showCreatorName,
          shortSummary,
          title,
          topicLabel:
            selectedTopic === "other"
              ? customTopic.trim() || "Custom category"
              : selectedTopicOption?.label ?? selectedTopic,
          urgencyLabel: urgencyLabel(urgencyLevel),
        }}
      />
    </section>
  );
}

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

function parseCoordinatePair(
  latitude: string,
  longitude: string,
): IssueCoordinates | null {
  if (!latitude.trim() || !longitude.trim()) {
    return null;
  }

  const parsedLatitude = Number(latitude);
  const parsedLongitude = Number(longitude);

  if (!Number.isFinite(parsedLatitude) || !Number.isFinite(parsedLongitude)) {
    return null;
  }

  if (
    parsedLatitude < -90 ||
    parsedLatitude > 90 ||
    parsedLongitude < -180 ||
    parsedLongitude > 180
  ) {
    return null;
  }

  return {
    latitude: parsedLatitude,
    longitude: parsedLongitude,
  };
}

function submissionProgressLabel(progress: IssueSubmissionProgress) {
  if (progress.phase === "creating") return "Creating request";
  return `Uploading ${progress.fileIndex}/${progress.fileCount}`;
}

function getRestrictionMessage(user: CroxUser | null) {
  if (!isCroxAccountRestricted(user)) {
    return "Room requests are not enabled for this account.";
  }
  const reason = user?.restriction_reason || "Contact support for details.";

  if (user?.account_status === "banned") {
    return `Your account is banned from posting. Reason: ${reason}`;
  }

  const until = user?.suspended_until
    ? ` until ${formatRestrictionDate(user.suspended_until)}`
    : "";
  return `Your account is suspended${until}. Reason: ${reason}`;
}

function formatRestrictionDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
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
