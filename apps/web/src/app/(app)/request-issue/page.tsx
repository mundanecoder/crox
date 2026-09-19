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
import { OptionInfoModalButton } from "@/components/app/option-info-list";
import { IssueRequestPreviewDialog } from "@/components/app/issue-request-preview-dialog";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createIssueRequest,
  listMyIssueRequests,
  uploadIssueRequestAttachment,
  type IssueRequest,
  type IssueRequestAttachmentUploadProgress,
} from "@/lib/crox-issue-requests";
import { indianStateOptions } from "@/lib/india-states";
import {
  issueScopeOptions,
  issueTopicOptions,
  normalizeCustomIssueTopic,
} from "@/lib/issue-taxonomy";
import {
  affectedGroupOptions,
  desiredOutcomeOptions,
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
  type IssueClipPolicy,
  type IssueCommentPolicy,
  type IssueCreatorIdentityPolicy,
  type IssueEvidencePolicy,
  type IssueOwnershipMode,
  type AffectedGroup,
  type DesiredOutcome,
  type IssueType,
  type IssueUrgencyLevel,
  type RoomIntent,
  type RoomType,
  toggleCaseListValue,
  urgencyLabel,
  urgencyOptions,
} from "@/lib/issue-brief";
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
  const [ownershipMode, setOwnershipMode] =
    useState<IssueOwnershipMode>("public_issue");
  const [roomType, setRoomType] = useState<RoomType>("issue");
  const [roomIntent, setRoomIntent] = useState<RoomIntent>("action_needed");
  const [issueType, setIssueType] = useState<IssueType | "">("");
  const [roomPolicies, setRoomPolicies] = useState<{
    comments_policy: IssueCommentPolicy;
    evidence_policy: IssueEvidencePolicy;
    clips_policy: IssueClipPolicy;
    creator_identity_policy: IssueCreatorIdentityPolicy;
  }>(() => defaultIssuePolicies("public_issue"));
  const [shortSummary, setShortSummary] = useState("");
  const [urgencyLevel, setUrgencyLevel] = useState<IssueUrgencyLevel | "">("");
  const [whyNow, setWhyNow] = useState("");
  const [publicInterestReason, setPublicInterestReason] = useState("");
  const [affectedGroups, setAffectedGroups] = useState<AffectedGroup[]>([]);
  const [affectedScope, setAffectedScope] = useState("");
  const [impactStartedAt, setImpactStartedAt] = useState("");
  const [isRecurring, setIsRecurring] = useState(false);
  const [responsibleParties, setResponsibleParties] = useState("");
  const [priorComplaintReference, setPriorComplaintReference] = useState("");
  const [officialDocumentNote, setOfficialDocumentNote] = useState("");
  const [desiredOutcomes, setDesiredOutcomes] = useState<DesiredOutcome[]>([]);
  const [firstPublicAction, setFirstPublicAction] = useState("");
  const [supportingLinks, setSupportingLinks] = useState("");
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
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submissionProgress, setSubmissionProgress] =
    useState<IssueSubmissionProgress | null>(null);
  const selectedTopicOption = issueTopicOptions.find(
    (option) => option.value === selectedTopic,
  );
  const selectedScopeOption = issueScopeOptions.find(
    (option) => option.label === selectedScope,
  );
  const selectedRoomTypeOption = roomTypeOptions.find(
    (option) => option.value === roomType,
  );
  const selectedRoomIntentOption = roomIntentOptions.find(
    (option) => option.value === roomIntent,
  );
  const scopeRequirements = getScopeRequirements(selectedScope);
  const locationLabel = getScopeLocationLabel({
    district,
    location,
    scope: selectedScope,
    state,
  });
  const needsActionDetails =
    roomIntent === "action_needed" || roomTypeNeedsIssueFrame(roomType);
  const imageEvidenceCount = attachments.filter((attachment) =>
    attachment.file.type.startsWith("image/"),
  ).length;
  const canCreateIssueRequest = can(croxUser, "issue_request:create");

  function handleRoomTypeChange(nextRoomType: RoomType) {
    setRoomType(nextRoomType);
    setRoomIntent(defaultRoomIntentForType(nextRoomType));
    if (nextRoomType === "personal_case") {
      setOwnershipMode("personal_issue");
      setRoomPolicies(defaultIssuePolicies("personal_issue"));
      setShowCreatorName(false);
      return;
    }
    if (ownershipMode === "personal_issue") {
      setOwnershipMode("public_issue");
      setRoomPolicies(defaultIssuePolicies("public_issue"));
    }
  }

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
    const frameId = window.requestAnimationFrame(() => {
      setState((current) => current || croxUser.state || "");
      setDistrict((current) => current || croxUser.district || "");
    });
    return () => window.cancelAnimationFrame(frameId);
  }, [croxUser]);

  async function refreshMine() {
    try {
      setIssueRequests(await listMyIssueRequests(getToken));
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Could not load your room requests.",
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
        setErrorMessage("Could not load your room requests.");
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
        "Public room requests are paused for launch. Please contribute to active rooms for now.",
      );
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

    if (needsActionDetails && affectedGroups.length === 0) {
      setErrorMessage("Select who is affected.");
      return;
    }

    if (needsActionDetails && affectedScope.trim().length < 10) {
      setErrorMessage("Add the affected count, area, or public scope.");
      return;
    }

    if (needsActionDetails && responsibleParties.trim().length < 2) {
      setErrorMessage("Add who should respond, or write unknown.");
      return;
    }

    if (needsActionDetails && desiredOutcomes.length === 0) {
      setErrorMessage("Select at least one desired outcome.");
      return;
    }

    if (needsActionDetails && firstPublicAction.trim().length < 20) {
      setErrorMessage("Add the first public action Croxz should support.");
      return;
    }

    if (scopeRequirements.state && state.trim().length < 2) {
      setErrorMessage("Add the state for this room.");
      return;
    }

    if (scopeRequirements.district && district.trim().length < 2) {
      setErrorMessage("Add the district for this room.");
      return;
    }

    if (scopeRequirements.place && location.trim().length < 2) {
      setErrorMessage("Add the primary place name.");
      return;
    }

    if (scopeRequirements.coordinates && !coordinates) {
      setErrorMessage("Choose the room location on the map.");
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
          comments_policy: roomPolicies.comments_policy,
          evidence_policy: roomPolicies.evidence_policy,
          clips_policy: roomPolicies.clips_policy,
          creator_identity_policy: roomPolicies.creator_identity_policy,
          affected_groups: affectedGroups,
          affected_scope: affectedScope.trim(),
          impact_started_at: impactStartedAt.trim() || null,
          is_recurring: isRecurring,
          responsible_parties: splitTextareaList(responsibleParties),
          prior_complaint_reference: priorComplaintReference.trim() || null,
          official_document_note: officialDocumentNote.trim() || null,
          desired_outcomes: desiredOutcomes,
          first_public_action: firstPublicAction.trim(),
          supporting_links: splitTextareaList(supportingLinks),
          scope: selectedScope,
          state: scopeRequirements.state ? state.trim() : null,
          district: scopeRequirements.district ? district.trim() : null,
          location: locationLabel,
          latitude: coordinates ? Number(coordinates.latitude.toFixed(6)) : null,
          longitude: coordinates ? Number(coordinates.longitude.toFixed(6)) : null,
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
      setShortSummary("");
      setUrgencyLevel("");
      setWhyNow("");
      setPublicInterestReason("");
      setAffectedGroups([]);
      setAffectedScope("");
      setImpactStartedAt("");
      setIsRecurring(false);
      setResponsibleParties("");
      setPriorComplaintReference("");
      setOfficialDocumentNote("");
      setDesiredOutcomes([]);
      setFirstPublicAction("");
      setSupportingLinks("");
      setState(croxUser?.state ?? "");
      setDistrict(croxUser?.district ?? "");
      setLocation("");
      setCoordinates(null);
      setEvidenceNote("");
      setShowCreatorName(false);
      setSelectedHelpTypes([]);
      setAttachments([]);
      setCustomTopic("");
      setOwnershipMode("public_issue");
      setRoomType("issue");
      setRoomIntent("action_needed");
      setRoomPolicies(defaultIssuePolicies("public_issue"));
      setStatusMessage(
        createdRequest.status === "approved"
          ? "Room published."
          : attachmentsToUpload.length > 0
            ? "Submitted with evidence files for moderator review."
            : "Submitted for moderator review.",
      );
      await refreshMine();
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
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
          Request room
        </p>
        <h1 className="mt-1 font-serif text-2xl font-semibold">
          Start with facts, not noise.
        </h1>
      </header>

      {!isCroxUserLoading && !canCreateIssueRequest ? (
        <section className="px-4 py-5">
          <div className="rounded-xl bg-muted/20 p-5 ring-1 ring-border/20 dark:ring-white/8">
            <div className="flex items-start gap-3">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:lock-clock-rounded" className="size-5" aria-hidden="true" />
              </span>
              <div>
                <h2 className="text-sm font-bold">Room requests are paused for launch.</h2>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">
                  Croxz is currently using moderator-created rooms so the first
                  public rooms stay focused and verified. You can still support,
                  comment, add evidence, and upload clips inside active rooms.
                </p>
                <Button size="sm" className="mt-4 bg-brand text-primary-foreground hover:bg-brand/90" asChild>
                  <Link href="/rooms">Browse rooms</Link>
                </Button>
              </div>
            </div>
          </div>
        </section>
      ) : null}

      {canCreateIssueRequest ? (
      <form className="space-y-5 px-4 py-5" onSubmit={submitRequest}>
        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[11px] font-black uppercase tracking-[0.16em] text-brand">
                Room type
              </p>
              <h2 className="mt-1 text-sm font-bold">
                Choose what kind of public room this should become.
              </h2>
            </div>
            <OptionInfoModalButton
              activeValue={roomType}
              label="Explain room types"
              options={roomTypeOptions}
            />
          </div>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Room type
              </span>
              <select
                value={roomType}
                onChange={(event) =>
                  handleRoomTypeChange(event.target.value as RoomType)
                }
                className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {roomTypeOptions.map((type) => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
              <span className="block text-[11px] leading-4 text-muted-foreground">
                {selectedRoomTypeOption?.hint}
              </span>
            </label>

            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Room intent
              </span>
              <select
                value={roomIntent}
                onChange={(event) => setRoomIntent(event.target.value as RoomIntent)}
                className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {roomIntentOptions.map((intent) => (
                  <option key={intent.value} value={intent.value}>
                    {intent.label}
                  </option>
                ))}
              </select>
              <span className="block text-[11px] leading-4 text-muted-foreground">
                {selectedRoomIntentOption?.hint}
              </span>
            </label>
          </div>
        </section>

        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div>
            <p className="text-[11px] font-black uppercase tracking-[0.16em] text-brand">
              Ownership
            </p>
            <h2 className="mt-1 text-sm font-bold">
              Decide whether this becomes a public record or an owner-sensitive case.
            </h2>
          </div>
          <div className="mt-4 grid gap-3 lg:grid-cols-2">
            {issueOwnershipOptions.map((option) => {
              const isSelected = ownershipMode === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setOwnershipMode(option.value);
                    setRoomPolicies(defaultIssuePolicies(option.value));
                    setShowCreatorName(false);
                  }}
                  className={cn(
                    "rounded-xl p-4 text-left ring-1 transition",
                    isSelected
                      ? "bg-brand/10 ring-brand/45"
                      : "bg-background ring-border/25 hover:ring-brand/35",
                  )}
                >
                  <span className="flex items-center gap-2 text-sm font-black">
                    <Icon
                      icon={
                        option.value === "public_issue"
                          ? "material-symbols:public-rounded"
                          : "material-symbols:person-shield-rounded"
                      }
                      className="size-4 text-brand"
                      aria-hidden="true"
                    />
                    {option.label}
                  </span>
                  <span className="mt-2 block text-xs leading-5 text-muted-foreground">
                    {option.summary}
                  </span>
                  <span className="mt-3 block rounded-lg bg-background/70 px-3 py-2 text-xs font-semibold leading-5 text-muted-foreground ring-1 ring-border/20">
                    {option.consequence}
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-[11px] font-black uppercase tracking-[0.16em] text-brand">
                Room brief
              </p>
              <h2 className="mt-1 text-sm font-bold">
                What is happening, where, why it matters, and why now?
              </h2>
            </div>
            <span className="rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              Section 1 of 7
            </span>
          </div>
          <div className="mt-4 space-y-4">
            <label className="block space-y-2">
              <span className="flex items-center justify-between gap-3 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Room title
                <span className="text-[10px] normal-case tracking-normal text-muted-foreground">
                  Min 12 characters
                </span>
              </span>
              <input
                ref={titleInputRef}
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Example: Waterlogging outside Hatigaon market"
                className="h-12 w-full rounded-lg bg-background px-4 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>

            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Topic / category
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

              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  {roomTypeNeedsIssueFrame(roomType) ? "Issue type" : "Public-interest frame"}
                </span>
                <select
                  value={issueType}
                  onChange={(event) => setIssueType(event.target.value as IssueType)}
                  className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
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
                <span className="block text-[11px] leading-4 text-muted-foreground">
                  {issueTypeOptions.find((option) => option.value === issueType)?.hint ??
                    "Choose the public-interest frame for review."}
                </span>
              </label>
            </div>

            {selectedTopic === "other" ? (
              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Custom category
                </span>
                <input
                  value={customTopic}
                  onChange={(event) => setCustomTopic(event.target.value)}
                  placeholder="Example: electricity, housing, public transport"
                  className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            ) : null}

            <label className="block space-y-2">
              <span className="flex items-center justify-between gap-3 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Short public summary
                <span className="text-[10px] normal-case tracking-normal text-muted-foreground">
                  {shortSummary.trim().length}/220
                </span>
              </span>
              <textarea
                value={shortSummary}
                onChange={(event) => setShortSummary(event.target.value)}
                rows={3}
                placeholder="One public-facing summary that can appear in the feed."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>

            <label className="block space-y-2">
              <span className="flex items-center justify-between gap-3 text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Detailed room context
                <span className="text-[10px] normal-case tracking-normal text-muted-foreground">
                  Min 80 characters
                </span>
              </span>
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={5}
                placeholder="Explain the room clearly enough for moderators, journalists, lawyers, or local volunteers to understand the public context."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>

            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Urgency level
                </span>
                <select
                  value={urgencyLevel}
                  onChange={(event) =>
                    setUrgencyLevel(event.target.value as IssueUrgencyLevel)
                  }
                  className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                >
                  <option value="">Select urgency</option>
                  {urgencyOptions.map((urgency) => (
                    <option key={urgency.value} value={urgency.value}>
                      {urgency.label}
                    </option>
                  ))}
                </select>
                <span className="block text-[11px] leading-4 text-muted-foreground">
                  {urgencyOptions.find((option) => option.value === urgencyLevel)
                    ?.hint ?? "Choose how quickly this needs attention."}
                </span>
              </label>

              <label className="block space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Public reach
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
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Why now?
                </span>
                <textarea
                  value={whyNow}
                  onChange={(event) => setWhyNow(event.target.value)}
                  rows={4}
                  placeholder="Explain what changed, what deadline exists, or what harm is ongoing."
                  className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Public-interest reason
                </span>
                <textarea
                  value={publicInterestReason}
                  onChange={(event) => setPublicInterestReason(event.target.value)}
                  rows={4}
                  placeholder="Explain why this is bigger than a private complaint."
                  className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            </div>
          </div>
        </section>

        <Panel title="Impact">
          <div className="space-y-4">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-muted-foreground">
                  Who is affected?
                </p>
                <span className="text-[11px] font-medium text-muted-foreground">
                  Required
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {affectedGroupOptions.map((option) => {
                  const isSelected = affectedGroups.includes(option.value);
                  return (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() =>
                        setAffectedGroups((current) =>
                          toggleCaseListValue(current, option.value),
                        )
                      }
                      className={cn(
                        "rounded-lg px-3 py-2 text-xs font-bold ring-1 transition",
                        isSelected
                          ? "bg-brand text-primary-foreground ring-brand"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Count, area, or scope affected
                </span>
                <textarea
                  value={affectedScope}
                  onChange={(event) => setAffectedScope(event.target.value)}
                  rows={3}
                  placeholder="Example: Around 300 families, one market road, and two school routes are affected."
                  className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
              <div className="space-y-3">
                <label className="block space-y-2">
                  <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    Since when?
                  </span>
                  <input
                    value={impactStartedAt}
                    onChange={(event) => setImpactStartedAt(event.target.value)}
                    placeholder="Example: Since June 2026 / after last monsoon"
                    className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                  />
                </label>
                <label className="flex items-center justify-between gap-3 rounded-lg bg-background px-3 py-3 ring-1 ring-border/25">
                  <span>
                    <span className="block text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                      Recurring issue
                    </span>
                    <span className="mt-1 block text-xs text-muted-foreground">
                      Mark this if the problem keeps returning.
                    </span>
                  </span>
                  <input
                    type="checkbox"
                    checked={isRecurring}
                    onChange={(event) => setIsRecurring(event.target.checked)}
                    className="size-4 accent-brand"
                  />
                </label>
              </div>
            </div>
          </div>
        </Panel>

        <Panel title="Accountability">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Who should respond?
              </span>
              <textarea
                value={responsibleParties}
                onChange={(event) => setResponsibleParties(event.target.value)}
                rows={4}
                placeholder="Add departments, contractors, authorities, or write unknown. One per line."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
            <div className="space-y-3">
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Previous complaint / reference
                </span>
                <input
                  value={priorComplaintReference}
                  onChange={(event) => setPriorComplaintReference(event.target.value)}
                  placeholder="Complaint number, RTI number, petition reference, or none"
                  className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Official document note
                </span>
                <textarea
                  value={officialDocumentNote}
                  onChange={(event) => setOfficialDocumentNote(event.target.value)}
                  rows={3}
                  placeholder="Mention notices, tenders, orders, budgets, court papers, or official replies."
                  className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            </div>
          </div>
        </Panel>

        <Panel title="Action needed">
          <div className="space-y-4">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-muted-foreground">
                  What outcome should happen?
                </p>
                <span className="text-[11px] font-medium text-muted-foreground">
                  Required
                </span>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {desiredOutcomeOptions.map((option) => {
                  const isSelected = desiredOutcomes.includes(option.value);
                  return (
                    <button
                      key={option.value}
                      type="button"
                      onClick={() =>
                        setDesiredOutcomes((current) =>
                          toggleCaseListValue(current, option.value),
                        )
                      }
                      className={cn(
                        "rounded-lg px-3 py-2 text-xs font-bold ring-1 transition",
                        isSelected
                          ? "bg-brand text-primary-foreground ring-brand"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      {option.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                First public action
              </span>
              <textarea
                value={firstPublicAction}
                onChange={(event) => setFirstPublicAction(event.target.value)}
                rows={3}
                placeholder="Example: Ask the district authority for a written public response and inspection date."
                className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
          </div>
        </Panel>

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
              <p className="rounded-lg bg-background/70 px-3 py-2 text-xs font-semibold leading-5 text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
                {scopeRequirements.copy}
              </p>
              {scopeRequirements.state ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  <label className="block space-y-1.5">
                    <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                      State
                    </span>
                    <select
                      value={state}
                      onChange={(event) => setState(event.target.value)}
                      className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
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
                  {scopeRequirements.district ? (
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
                  ) : null}
                </div>
              ) : null}
              {scopeRequirements.place ? (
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
              ) : null}
              {scopeRequirements.coordinates ? (
                <IssueLocationPicker
                  value={coordinates}
                  onChange={setCoordinates}
                />
              ) : null}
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
                imageEvidenceCount > 0
                  ? "bg-brand/10 text-brand"
                  : "bg-background text-muted-foreground ring-1 ring-border/20",
              )}
            >
              {imageEvidenceCount} issue photo{imageEvidenceCount === 1 ? "" : "s"} added.
          Evidence can be attached now or added after the room exists.
            </p>
          </Panel>
        </section>

        <Panel title="Supporting documents">
          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Source links
            </span>
            <textarea
              value={supportingLinks}
              onChange={(event) => setSupportingLinks(event.target.value)}
              rows={4}
              placeholder="Add news links, public documents, official pages, or social posts. One link per line."
              className="w-full resize-none rounded-lg bg-background px-4 py-3 text-sm leading-6 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
        </Panel>

        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <IssueBylineChoice
            showCreatorName={
              roomPolicies.creator_identity_policy === "show_creator" &&
              showCreatorName
            }
            userName={user?.fullName ?? user?.firstName ?? "your name"}
            onChange={(nextValue) => {
              setShowCreatorName(nextValue);
              setRoomPolicies((current) => ({
                ...current,
                creator_identity_policy: nextValue
                  ? "show_creator"
                  : "hide_creator_publicly",
              }));
            }}
          />
          <p className="mt-3 rounded-lg bg-background/70 px-3 py-2 text-xs leading-5 text-muted-foreground ring-1 ring-border/20">
            {ownershipMode === "public_issue"
              ? "If approved, this room may remain public even if your account is removed. You can hide your public identity."
              : "Personal cases keep you as the case owner. Public contributions start restricted and closure can be requested later."}
          </p>
        </section>

        <Panel title="Review before submit">
          <div className="grid gap-3 md:grid-cols-2">
            <ReviewFact label="Problem" value={title || "Title not added yet"} />
            <ReviewFact
              label="Urgency"
              value={urgencyLabel(urgencyLevel) ?? "Urgency not selected"}
            />
            <ReviewFact
              label="Affected"
              value={
                affectedGroups.length > 0
                  ? `${affectedGroups.length} group${affectedGroups.length === 1 ? "" : "s"} selected`
                  : "Affected people not selected"
              }
            />
            <ReviewFact
              label="Responsible"
              value={
                splitTextareaList(responsibleParties).join(", ") ||
                "Responsible party not added"
              }
            />
            <ReviewFact
              label="Requested action"
              value={
                desiredOutcomes.length > 0
                  ? `${desiredOutcomes.length} action${desiredOutcomes.length === 1 ? "" : "s"} selected`
                  : "Action not selected"
              }
            />
            <ReviewFact
              label="Location"
              value={coordinates ? `${location || "Pinned location"} is pinned` : "Map pin not set"}
            />
          </div>
        </Panel>

        <section className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-bold text-foreground">Public preview</p>
              <p className="mt-1 text-xs font-medium text-muted-foreground">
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
        </section>

        <section className="rounded-xl bg-brand/10 p-4 ring-1 ring-brand/15">
          <div className="flex items-start gap-3">
            <Icon icon="material-symbols:verified-user-rounded" className="mt-0.5 size-5 shrink-0 text-brand" aria-hidden="true" />
            <p className="text-sm leading-6 text-muted-foreground">
              Room requests are not public immediately. Moderators check duplicate rooms, evidence quality, scope, public value, and fake-issue challenges before approval.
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
      <IssueRequestPreviewDialog
        isOpen={isPreviewOpen}
        onClose={() => setIsPreviewOpen(false)}
        preview={{
          attachments,
          creatorImageUrl: user?.imageUrl,
          creatorName: user?.fullName ?? user?.firstName ?? "Croxz user",
          description,
          issueTypeLabel: issueTypeLabel(issueType),
          location: locationLabel,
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

function getScopeRequirements(scope: string) {
  const key = scopeKey(scope);

  if (key === "india_wide") {
    return {
      coordinates: false,
      copy: "National rooms do not need a state, place name, or map pin.",
      district: false,
      place: false,
      state: false,
    };
  }

  if (key === "state") {
    return {
      coordinates: false,
      copy: "State-wide rooms need only the affected state. Exact place and map pin are optional later.",
      district: false,
      place: false,
      state: true,
    };
  }

  if (key === "district") {
    return {
      coordinates: false,
      copy: "District rooms need the affected state and district. Exact place and map pin are optional later.",
      district: true,
      place: false,
      state: true,
    };
  }

  return {
    coordinates: true,
    copy: "Locality rooms need a specific place and map pin so moderators can verify the affected area.",
    district: false,
    place: true,
    state: true,
  };
}

function getScopeLocationLabel({
  district,
  location,
  scope,
  state,
}: {
  district: string;
  location: string;
  scope: string;
  state: string;
}) {
  const trimmedLocation = location.trim();
  if (trimmedLocation) return trimmedLocation;

  const key = scopeKey(scope);
  const trimmedState = state.trim();
  const trimmedDistrict = district.trim();

  if (key === "india_wide") return "India-wide";
  if (key === "district" && trimmedDistrict && trimmedState) {
    return `${trimmedDistrict}, ${trimmedState}`;
  }
  if (key === "state" && trimmedState) return trimmedState;
  return "";
}

function scopeKey(scope: string) {
  return scope.trim().toLowerCase().replace(/[-\s]+/g, "_");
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

function ReviewFact({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-background/70 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
        {label}
      </p>
      <p className="mt-1 text-sm font-semibold text-foreground">{value}</p>
    </div>
  );
}

function splitTextareaList(value: string) {
  return value
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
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
