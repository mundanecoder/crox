import {
  croxApiErrorMessage,
  croxApiFetch,
  croxPublicApiFetch,
  croxPublicMediaUrl,
} from "@/lib/crox-api";
import type {
  IssueComment as IssueRoomComment,
  IssueRoom,
  IssueStatus,
} from "@/lib/crox-data";
import {
  roomIntentLabel,
  roomTypeLabel,
  type AffectedGroup,
  type DesiredOutcome,
  type IssueClipPolicy,
  type IssueCommentPolicy,
  type IssueCreatorIdentityPolicy,
  type IssueEvidencePolicy,
  type IssueOwnershipMode,
  type IssueType,
  type IssueUrgencyLevel,
  type RoomIntent,
  type RoomType,
} from "@/lib/issue-brief";

type GetToken = () => Promise<string | null>;

export type Issue = {
  id: string;
  source_issue_request_id: string | null;
  creator_user_id: string;
  creator_display_name: string;
  creator_handle: string;
  creator_avatar_url: string | null;
  creator_profile_is_public: boolean;
  approved_by_user_id: string | null;
  slug: string;
  title: string;
  description: string;
  topic: string;
  room_type: RoomType;
  room_intent: RoomIntent;
  issue_type: IssueType | null;
  short_summary: string | null;
  urgency_level: IssueUrgencyLevel | null;
  why_now: string | null;
  public_interest_reason: string | null;
  ownership_mode: IssueOwnershipMode;
  comments_policy: IssueCommentPolicy;
  evidence_policy: IssueEvidencePolicy;
  clips_policy: IssueClipPolicy;
  creator_identity_policy: IssueCreatorIdentityPolicy;
  affected_groups: AffectedGroup[] | null;
  affected_scope: string | null;
  impact_started_at: string | null;
  is_recurring: boolean | null;
  responsible_parties: string[] | null;
  prior_complaint_reference: string | null;
  official_document_note: string | null;
  desired_outcomes: DesiredOutcome[] | null;
  first_public_action: string | null;
  supporting_links: string[] | null;
  scope: string;
  state: string | null;
  district: string | null;
  location: string;
  latitude: number | null;
  longitude: number | null;
  evidence_note: string;
  show_creator_name: boolean;
  approved_help_types: string[];
  help_assignments: IssueHelpAssignment[];
  primary_image_file_name: string | null;
  primary_image_content_type: string | null;
  primary_image_url: string | null;
  evidence_count: number;
  evidence_files: Array<{
    id: string;
    attachment_type: "image" | "video" | "audio" | "document" | "other";
    file_name: string;
    content_type: string;
    size_bytes: number;
    support_count: number;
    url: string | null;
    created_at: string;
  }>;
  comment_count: number;
  comments: PublicIssueComment[];
  challenge_count: number;
  challenges: PublicIssueChallenge[];
  activity_items: PublicIssueActivity[];
  watcher_count: number;
  affected_count: number;
  signal_window_ends_at: string | null;
  status: "open" | "resolved" | "archived";
  created_at: string;
  updated_at: string;
};

export type IssueSignalType =
  | "accurate"
  | "saw_locally"
  | "wrong_location"
  | "needs_more_evidence"
  | "might_be_false"
  | "duplicate"
  | "sensitive_or_private";

export type IssueSignal = {
  id: string;
  issue_id: string;
  issue_slug: string;
  signal_type: IssueSignalType;
  message: string | null;
  user_id: string;
  user_display_name: string;
  user_handle: string | null;
  user_avatar_url: string | null;
  created_at: string;
  updated_at: string;
};

export type IssueSignalSummary = {
  window_ends_at: string;
  is_window_open: boolean;
  my_signal: IssueSignal | null;
  counts: Record<IssueSignalType, number>;
  recent_signals: IssueSignal[];
};

export type PublicIssueActivity = {
  event_type:
    | "room_opened"
    | "evidence_approved"
    | "comment_approved"
    | "challenge_accepted"
    | "watch_added"
    | "affected_marked";
  label: string;
  subject: string | null;
  actor_display_name: string | null;
  occurred_at: string;
};

export type IssueCommentStatus =
  | "pending_review"
  | "visible"
  | "rejected"
  | "hidden"
  | "deleted";
export type IssueChallengeStatus = "pending_review" | "accepted" | "rejected";
export type IssueHelpApplicationStatus = "pending_review" | "approved" | "rejected";
export type IssueReportReason =
  | "false_or_misleading"
  | "wrong_issue"
  | "sensitive_or_private"
  | "harassment_or_abuse"
  | "spam"
  | "other";
export type IssueContentReportStatus =
  | "pending_review"
  | "dismissed"
  | "actioned";
export type IssueContentReportTargetType =
  | "issue"
  | "comment"
  | "video_update";

export type IssueHelpAssignment = {
  help_type: string;
  user_id: string;
  display_name: string;
  handle: string;
  status: "active" | "removed";
};

export type IssueHelpApplication = {
  id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  applicant_user_id: string;
  applicant_display_name: string;
  applicant_handle: string;
  help_type: string;
  note: string;
  credential_note: string;
  status: IssueHelpApplicationStatus;
  reviewed_by_user_id: string | null;
  review_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type PublicIssueChallenge = {
  id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  challenger_user_id: string;
  challenger_display_name: string;
  challenger_handle: string;
  reason: string;
  details: string;
  evidence_note: string;
  status: IssueChallengeStatus;
  reviewed_by_user_id: string | null;
  review_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type PublicIssueComment = {
  id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  author_user_id: string;
  author_display_name: string;
  author_handle: string;
  author_avatar_url: string | null;
  author_role: string;
  parent_comment_id: string | null;
  body: string;
  status: IssueCommentStatus;
  support_count: number;
  review_reason: string | null;
  created_at: string;
  updated_at: string;
  replies: PublicIssueComment[];
};

export type IssueCommentPage = {
  items: PublicIssueComment[];
  total: number;
  limit: number;
  offset: number;
};

export type IssueChallengePage = {
  items: PublicIssueChallenge[];
  total: number;
  limit: number;
  offset: number;
};

export type IssueReport = {
  id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  reporter_user_id: string;
  reporter_display_name: string;
  reason: IssueReportReason;
  message: string | null;
  created_at: string;
  updated_at: string;
};

export type IssueCommentReport = IssueReport & {
  comment_id: string;
};

export type IssueContentReport = {
  id: string;
  target_type: IssueContentReportTargetType;
  target_id: string;
  issue_id: string;
  issue_slug: string;
  issue_title: string;
  target_title: string;
  target_excerpt: string;
  target_status: string;
  safety_frame_object_keys: string[];
  safety_frame_urls: string[];
  reporter_user_id: string;
  reporter_display_name: string;
  reporter_email: string | null;
  reason: IssueReportReason;
  message: string | null;
  status: IssueContentReportStatus;
  created_at: string;
  updated_at: string;
  reviewed_by_user_id: string | null;
  review_reason: string | null;
  reviewed_at: string | null;
};

export type IssueContentReportPage = {
  items: IssueContentReport[];
  total: number;
  limit: number;
  offset: number;
};

export type IssueHelpApplicationPage = {
  items: IssueHelpApplication[];
  total: number;
  limit: number;
  offset: number;
};

export type IssuePage = {
  items: Issue[];
  total: number;
  limit: number;
  offset: number;
};

export type PublicIssueEvidence = Issue["evidence_files"][number];

export type IssueEngagement = {
  watcher_count: number;
  affected_count: number;
  is_watching: boolean;
  is_affected: boolean;
};

function toPublicIssueMediaUrls(issue: Issue): Issue {
  return {
    ...issue,
    primary_image_url: issue.primary_image_file_name
      ? croxPublicMediaUrl(`issues/${issue.slug}/primary-image`)
      : issue.primary_image_url,
    evidence_files: issue.evidence_files.map((file) => ({
      ...file,
      url: file.url ? croxPublicMediaUrl(`evidence/${file.id}`) : file.url,
    })),
  };
}

export async function listIssues(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/issues", {
    getToken,
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Issues could not be loaded."));
  }

  return ((await response.json()) as Issue[]).map(toPublicIssueMediaUrls);
}

export async function listPublicIssues() {
  const response = await croxPublicApiFetch("/api/v1/issues", {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Issues could not be loaded."));
  }

  return ((await response.json()) as Issue[]).map(toPublicIssueMediaUrls);
}

export async function listModerationIssues(
  getToken: GetToken,
  params: {
    limit?: number;
    offset?: number;
    search?: string;
    status?: Issue["status"] | "all";
  } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));
  if (params.search?.trim()) {
    searchParams.set("search", params.search.trim());
  }
  if (params.status && params.status !== "all") {
    searchParams.set("status", params.status);
  }

  const response = await croxApiFetch(
    `/api/v1/issues/moderation/all?${searchParams}`,
    {
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Issue rooms could not be loaded."),
    );
  }

  return (await response.json()) as IssuePage;
}

export async function updateModerationIssueStatus(
  slug: string,
  payload: { status: Extract<Issue["status"], "open" | "archived">; reason: string },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/moderation/${slug}/status`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Issue visibility could not be changed."),
    );
  }

  return toPublicIssueMediaUrls((await response.json()) as Issue);
}

export async function updateModerationIssueRoomPolicy(
  slug: string,
  payload: {
    ownership_mode: IssueOwnershipMode;
    comments_policy: IssueCommentPolicy;
    evidence_policy: IssueEvidencePolicy;
    clips_policy: IssueClipPolicy;
    creator_identity_policy: IssueCreatorIdentityPolicy;
    reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/moderation/${slug}/room-policy`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Issue room policy could not be changed."),
    );
  }

  return (await response.json()) as Issue;
}

export async function listContentReportReviewQueue(
  getToken: GetToken,
  params: {
    limit?: number;
    offset?: number;
    status?: IssueContentReportStatus;
    targetType?: IssueContentReportTargetType | "all";
  } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));
  if (params.status) {
    searchParams.set("status", params.status);
  }
  if (params.targetType && params.targetType !== "all") {
    searchParams.set("target_type", params.targetType);
  }

  const response = await croxApiFetch(
    `/api/v1/issues/moderation/reports?${searchParams}`,
    { getToken },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Reported content could not be loaded."),
    );
  }

  return (await response.json()) as IssueContentReportPage;
}

export async function reviewContentReport(
  report: Pick<IssueContentReport, "id" | "target_type">,
  payload: { status: Exclude<IssueContentReportStatus, "pending_review">; review_reason: string },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/moderation/reports/${report.target_type}/${report.id}`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Report review could not be saved."),
    );
  }

  return (await response.json()) as IssueContentReport;
}

export async function applyContentReportTargetAction(
  report: Pick<IssueContentReport, "id" | "target_type">,
  payload: { action: "hide" | "restore"; reason: string },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/moderation/reports/${report.target_type}/${report.id}/target-action`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Reported content could not be updated."),
    );
  }

  return (await response.json()) as IssueContentReport;
}

export async function getIssueBySlug(slug: string) {
  const response = await croxPublicApiFetch(`/api/v1/issues/${slug}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Issue could not be loaded."));
  }

  return (await response.json()) as Issue;
}

export async function getIssueEngagement(slug: string, getToken: GetToken) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/engagement`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room status could not be loaded."),
    );
  }

  return (await response.json()) as IssueEngagement;
}

export async function getIssueSignals(slug: string, getToken: GetToken) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/signals`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Community signals could not be loaded."),
    );
  }

  return (await response.json()) as IssueSignalSummary;
}

export async function createIssueSignal(
  slug: string,
  payload: { signal_type: IssueSignalType; message?: string | null },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/signals`, {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Community signal could not be saved."),
    );
  }

  return (await response.json()) as IssueSignal;
}

export async function reportIssue(
  slug: string,
  payload: { reason: IssueReportReason; message?: string | null },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/reports`, {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Report could not be sent."));
  }

  return (await response.json()) as IssueReport;
}

export async function reportIssueComment(
  commentId: string,
  payload: { reason: IssueReportReason; message?: string | null },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/comments/${commentId}/reports`, {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Report could not be sent."));
  }

  return (await response.json()) as IssueCommentReport;
}

const pendingCommentIdempotencyKeys = new Map<string, string>();

export async function listIssueComments(slug: string) {
  const response = await croxPublicApiFetch(`/api/v1/issues/${slug}/comments`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Comments could not be loaded."),
    );
  }

  return (await response.json()) as PublicIssueComment[];
}

export async function createIssueComment(
  slug: string,
  payload: { body: string; parent_comment_id?: string | null },
  getToken: GetToken,
) {
  const requestIdentity = JSON.stringify([
    slug,
    payload.body.trim(),
    payload.parent_comment_id ?? null,
  ]);
  const idempotencyKey =
    pendingCommentIdempotencyKeys.get(requestIdentity) ?? crypto.randomUUID();
  pendingCommentIdempotencyKeys.set(requestIdentity, idempotencyKey);
  const response = await croxApiFetch(`/api/v1/issues/${slug}/comments`, {
    method: "POST",
    getToken,
    headers: { "Idempotency-Key": idempotencyKey },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    if (response.status >= 400 && response.status < 500) {
      pendingCommentIdempotencyKeys.delete(requestIdentity);
    }
    throw new Error(
      await croxApiErrorMessage(response, "Comment could not be submitted."),
    );
  }

  const comment = (await response.json()) as PublicIssueComment;
  pendingCommentIdempotencyKeys.delete(requestIdentity);
  return comment;
}

export async function deleteIssueComment(commentId: string, getToken: GetToken) {
  const response = await croxApiFetch(`/api/v1/issues/comments/${commentId}`, {
    method: "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Comment could not be deleted."),
    );
  }

  return (await response.json()) as PublicIssueComment;
}

export async function createIssueChallenge(
  slug: string,
  payload: { reason: string; details: string; evidence_note: string },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/challenges`, {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Challenge could not be submitted."),
    );
  }

  return (await response.json()) as PublicIssueChallenge;
}

export async function createIssueHelpApplication(
  slug: string,
  payload: { help_type: string; note: string; credential_note: string },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/help-applications`, {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Help offer could not be submitted."),
    );
  }

  return (await response.json()) as IssueHelpApplication;
}

export async function listIssueHelpApplicationReviewQueue(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(
    `/api/v1/issues/help-applications/review-queue?${searchParams}`,
    {
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Help offer queue could not be loaded."),
    );
  }

  return (await response.json()) as IssueHelpApplicationPage;
}

export async function reviewIssueHelpApplication(
  applicationId: string,
  payload: {
    status: Exclude<IssueHelpApplicationStatus, "pending_review">;
    review_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/help-applications/${applicationId}/review`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Help offer review could not be saved."),
    );
  }

  return (await response.json()) as IssueHelpApplication;
}

export async function listIssueChallengeReviewQueue(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(
    `/api/v1/issues/challenges/review-queue?${searchParams}`,
    {
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Challenge queue could not be loaded."),
    );
  }

  return (await response.json()) as IssueChallengePage;
}

export async function reviewIssueChallenge(
  challengeId: string,
  payload: {
    status: Exclude<IssueChallengeStatus, "pending_review">;
    review_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/challenges/${challengeId}/review`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Challenge review could not be saved."),
    );
  }

  return (await response.json()) as PublicIssueChallenge;
}

export async function listIssueCommentReviewQueue(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(
    `/api/v1/issues/comments/review-queue?${searchParams}`,
    {
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Comment queue could not be loaded."),
    );
  }

  return (await response.json()) as IssueCommentPage;
}

export async function reviewIssueComment(
  commentId: string,
  payload: {
    status: Exclude<IssueCommentStatus, "pending_review" | "deleted">;
    review_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issues/comments/${commentId}/review`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Comment review could not be saved."),
    );
  }

  return (await response.json()) as PublicIssueComment;
}

export async function setIssueCommentSupport(
  commentId: string,
  isSupporting: boolean,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/comments/${commentId}/support`, {
    method: isSupporting ? "POST" : "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Comment support could not be updated."),
    );
  }

  return (await response.json()) as PublicIssueComment;
}

export async function setIssueEvidenceSupport(
  attachmentId: string,
  isSupporting: boolean,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/evidence/${attachmentId}/support`, {
    method: isSupporting ? "POST" : "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Evidence support could not be updated."),
    );
  }

  return (await response.json()) as PublicIssueEvidence;
}

export async function setIssueWatching(
  slug: string,
  isWatching: boolean,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/watch`, {
    method: isWatching ? "POST" : "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room watch status could not be updated."),
    );
  }

  return (await response.json()) as Issue;
}

export async function setIssueAffected(
  slug: string,
  isAffected: boolean,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issues/${slug}/affected`, {
    method: isAffected ? "POST" : "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Affected status could not be updated."),
    );
  }

  return (await response.json()) as Issue;
}

export function issueToRoom(issue: Issue): IssueRoom {
  return {
    slug: issue.slug,
    title: issue.title,
    topic: toTitleCase(issue.topic),
    roomType: issue.room_type,
    roomTypeLabel: roomTypeLabel(issue.room_type),
    roomIntent: issue.room_intent,
    roomIntentLabel: roomIntentLabel(issue.room_intent),
    issueType: issue.issue_type,
    issueTypeLabel: issue.issue_type ? toTitleCase(issue.issue_type.replaceAll("_", " ")) : undefined,
    urgencyLevel: issue.urgency_level,
    whyNow: issue.why_now,
    publicInterestReason: issue.public_interest_reason,
    affectedGroups: (issue.affected_groups ?? []).map((item) =>
      toTitleCase(item.replaceAll("_", " ")),
    ),
    affectedScope: issue.affected_scope,
    impactStartedAt: issue.impact_started_at,
    isRecurring: issue.is_recurring,
    responsibleParties: issue.responsible_parties ?? [],
    priorComplaintReference: issue.prior_complaint_reference,
    officialDocumentNote: issue.official_document_note,
    desiredOutcomes: (issue.desired_outcomes ?? []).map((item) =>
      toTitleCase(item.replaceAll("_", " ")),
    ),
    firstPublicAction: issue.first_public_action,
    supportingLinks: issue.supporting_links ?? [],
    status: mapIssueStatus(issue.status),
    scope: issue.scope,
    state: issue.state ?? undefined,
    district: issue.district ?? undefined,
    location: issue.location,
    coordinates:
      issue.latitude !== null && issue.longitude !== null
        ? `${issue.latitude.toFixed(5)}, ${issue.longitude.toFixed(5)}`
        : "Location pending",
    lngLat: [issue.longitude ?? 82.8, issue.latitude ?? 22.8],
    summary: issue.short_summary || issue.description,
    image: issue.primary_image_url ?? undefined,
    createdBy: issue.creator_display_name,
    createdByHandle: issue.creator_handle,
    createdByAvatarUrl: issue.creator_avatar_url ?? undefined,
    creatorProfileIsPublic: issue.creator_profile_is_public,
    creatorRole: "Issue requester",
    createdAt: formatDate(issue.created_at),
    evidence: issue.evidence_count,
    discussion: issue.comment_count,
    challenge: issue.challenge_count,
    helpNeeded: issue.approved_help_types,
    helpAssignments: (issue.help_assignments ?? []).map((assignment) => ({
      helpType: assignment.help_type,
      userId: assignment.user_id,
      displayName: assignment.display_name,
      handle: assignment.handle,
      status: assignment.status,
    })),
    watcherCount: issue.watcher_count,
    affectedCount: issue.affected_count,
    affected: formatCount(issue.affected_count),
    supporters: formatCount(issue.watcher_count),
    needs:
      issue.desired_outcomes && issue.desired_outcomes.length > 0
        ? issue.desired_outcomes.map((item) => toTitleCase(item.replaceAll("_", " ")))
        : ["Evidence review", "Local verification", "Moderator updates"],
    accountable:
      issue.responsible_parties && issue.responsible_parties.length > 0
        ? issue.responsible_parties
        : ["Responsibility under review"],
    progress: [
      "Issue approved",
      "Room opened",
      issue.first_public_action ?? "Evidence review started",
    ],
    experts: [],
    evidenceItems: issue.evidence_note
      ? [
          {
            label: "Initial evidence note",
            detail: issue.evidence_note,
            status: issue.evidence_count > 0 ? "Verified" : "Needs source",
          },
        ]
      : [],
    evidenceFiles: issue.evidence_files.map((file) => ({
      id: file.id,
      type: file.attachment_type,
      fileName: file.file_name,
      contentType: file.content_type,
      sizeBytes: file.size_bytes,
      support: file.support_count,
      url: file.url ?? undefined,
      createdAt: formatDate(file.created_at),
    })),
    activity: issue.activity_items.map(activityToRoomActivity),
    challenges: issue.challenges.map(challengeToRoomChallenge),
    comments: issue.comments.map(commentToRoomComment),
  };
}

function activityToRoomActivity(activity: PublicIssueActivity): NonNullable<IssueRoom["activity"]>[number] {
  return {
    label: activityLabel(activity),
    time: formatDate(activity.occurred_at),
    status: activityStatus(activity.event_type),
  };
}

function activityLabel(activity: PublicIssueActivity) {
  if (activity.event_type === "evidence_approved") {
    return activity.subject
      ? `Evidence verified: ${activity.subject}`
      : "Evidence verified";
  }
  if (activity.event_type === "comment_approved") {
    return activity.actor_display_name
      ? `Comment approved from ${activity.actor_display_name}`
      : "Comment approved";
  }
  if (activity.event_type === "challenge_accepted") {
    return activity.subject
      ? `Challenge verified: ${activity.subject}`
      : "Challenge verified";
  }
  if (activity.event_type === "watch_added") {
    return activity.actor_display_name
      ? `${activity.actor_display_name} started watching`
      : "Someone started watching";
  }
  if (activity.event_type === "affected_marked") {
    return activity.actor_display_name
      ? `${activity.actor_display_name} marked affected`
      : "Affected person joined";
  }
  return activity.label;
}

function activityStatus(
  eventType: PublicIssueActivity["event_type"],
): NonNullable<IssueRoom["activity"]>[number]["status"] {
  if (eventType === "room_opened") return "Action";
  if (eventType === "watch_added" || eventType === "affected_marked") {
    return "Action";
  }
  return "Verified";
}

function challengeToRoomChallenge(challenge: PublicIssueChallenge) {
  return {
    id: challenge.id,
    challenger: challenge.challenger_display_name,
    challengerHandle: challenge.challenger_handle,
    reason: challenge.reason,
    details: challenge.details,
    evidenceNote: challenge.evidence_note,
    time: formatDate(challenge.reviewed_at ?? challenge.created_at),
  };
}

function commentToRoomComment(comment: PublicIssueComment): IssueRoomComment {
  return {
    id: comment.id,
    authorUserId: comment.author_user_id,
    author: comment.author_display_name,
    authorHandle: comment.author_handle,
    authorAvatarUrl: comment.author_avatar_url ?? undefined,
    role: toTitleCase(comment.author_role),
    time: formatDate(comment.created_at),
    status: comment.status === "deleted" ? "Deleted" : "Verified",
    body: comment.body,
    support: comment.support_count,
    replies: comment.replies.map(commentToRoomComment),
  };
}

function formatCount(value: number) {
  if (value < 1000) return String(value);
  if (value < 100000) return `${(value / 1000).toFixed(1)}K`;
  return `${Math.round(value / 1000)}K`;
}

function mapIssueStatus(status: Issue["status"]): IssueStatus {
  if (status === "resolved") return "Action planned";
  if (status === "archived") return "Moderator review";
  return "Evidence gathering";
}

function toTitleCase(value: string) {
  return value
    .split(/[\s_-]+/)
    .filter(Boolean)
    .map((part) => `${part.charAt(0).toUpperCase()}${part.slice(1)}`)
    .join(" ");
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}
