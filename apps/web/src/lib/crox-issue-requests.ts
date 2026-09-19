import { croxApiErrorMessage, croxApiFetch, croxApiUrl } from "@/lib/crox-api";
import type { CroxPlatformRole } from "@/lib/crox-permissions";
import type {
  AffectedGroup,
  DesiredOutcome,
  IssueClipPolicy,
  IssueCommentPolicy,
  IssueCreatorIdentityPolicy,
  IssueEvidencePolicy,
  IssueOwnershipMode,
  RoomIntent,
  RoomType,
  IssueType,
  IssueUrgencyLevel,
} from "@/lib/issue-brief";

type GetToken = () => Promise<string | null>;

export class IssueRequestApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "IssueRequestApiError";
  }
}

async function issueRequestApiError(response: Response, fallback: string) {
  return new IssueRequestApiError(
    await croxApiErrorMessage(response, fallback),
    response.status,
  );
}

export type IssueRequestStatus =
  | "submitted"
  | "approved"
  | "rejected"
  | "duplicate_redirected";
export type DuplicateCheckStatus = "not_checked" | "clear" | "possible_duplicate";
export type AssignedToFilter = "all" | "me" | "unassigned";
export type IssueRequestAttachmentStatus =
  | "pending_review"
  | "approved"
  | "rejected"
  | "hidden"
  | "removal_requested"
  | "removed"
  | "cancelled";
export type EvidenceAction =
  | "evidence.view"
  | "evidence.add"
  | "evidence.edit_unapproved"
  | "evidence.delete_unapproved"
  | "evidence.review"
  | "evidence.approve"
  | "evidence.reject"
  | "evidence.hide"
  | "evidence.request_removal"
  | "evidence.approve_removal"
  | "evidence.deny_removal"
  | "evidence.restore"
  | "evidence.emergency_remove";
export type IssueRequestEvidenceReasonCode =
  | "privacy_risk"
  | "personal_information"
  | "wrong_document"
  | "duplicate_evidence"
  | "misleading_context"
  | "copyright_complaint"
  | "illegal_content"
  | "abusive_content"
  | "irrelevant_evidence"
  | "fabricated_or_unverifiable"
  | "safety_risk"
  | "user_requested_removal";
export type IssueRequestStorageCleanupStatus =
  | "pending"
  | "scheduled"
  | "completed"
  | "failed";

export type IssueRequest = {
  id: string;
  creator_user_id: string;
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
  requested_help_types: string[];
  approved_help_types: string[];
  duplicate_check_status: DuplicateCheckStatus;
  possible_duplicate_issue_request_id: string | null;
  duplicate_of_issue_id: string | null;
  duplicate_redirected_at: string | null;
  status: IssueRequestStatus;
  reviewed_by_user_id: string | null;
  assigned_reviewer_user_id: string | null;
  review_reason: string | null;
  reviewed_at: string | null;
  pending_title: string | null;
  pending_description: string | null;
  pending_topic: string | null;
  pending_room_type: RoomType | null;
  pending_room_intent: RoomIntent | null;
  pending_issue_type: IssueType | null;
  pending_short_summary: string | null;
  pending_urgency_level: IssueUrgencyLevel | null;
  pending_why_now: string | null;
  pending_public_interest_reason: string | null;
  pending_ownership_mode: IssueOwnershipMode | null;
  pending_comments_policy: IssueCommentPolicy | null;
  pending_evidence_policy: IssueEvidencePolicy | null;
  pending_clips_policy: IssueClipPolicy | null;
  pending_creator_identity_policy: IssueCreatorIdentityPolicy | null;
  pending_affected_groups: AffectedGroup[] | null;
  pending_affected_scope: string | null;
  pending_impact_started_at: string | null;
  pending_is_recurring: boolean | null;
  pending_responsible_parties: string[] | null;
  pending_prior_complaint_reference: string | null;
  pending_official_document_note: string | null;
  pending_desired_outcomes: DesiredOutcome[] | null;
  pending_first_public_action: string | null;
  pending_supporting_links: string[] | null;
  pending_scope: string | null;
  pending_state: string | null;
  pending_district: string | null;
  pending_location: string | null;
  pending_latitude: number | null;
  pending_longitude: number | null;
  pending_evidence_note: string | null;
  pending_show_creator_name: boolean | null;
  pending_requested_help_types: string[] | null;
  pending_duplicate_check_status: DuplicateCheckStatus | null;
  pending_possible_duplicate_issue_request_id: string | null;
  pending_update_created_at: string | null;
  created_at: string;
  updated_at: string;
};

export type IssueRequestPage = {
  items: IssueRequest[];
  total: number;
  limit: number;
  offset: number;
};

export type ReviewQueueParams = {
  assignedTo?: AssignedToFilter;
  duplicateCheckStatus?: DuplicateCheckStatus;
  createdAfter?: string;
  limit?: number;
  offset?: number;
  search?: string;
  scope?: string;
  topic?: string;
};

export type IssueRequestReviewer = {
  id: string;
  email: string | null;
  display_name: string | null;
  platform_role: CroxPlatformRole;
};

export type IssueRequestAttachmentType =
  | "image"
  | "video"
  | "audio"
  | "document"
  | "other";
export type IssueRequestEvidenceType =
  | "official_document"
  | "government_link"
  | "news_article"
  | "photo"
  | "video"
  | "user_statement"
  | "complaint_reference"
  | "court_order"
  | "notice"
  | "receipt"
  | "other";
export type IssueRequestAttachmentVisibility = "private" | "public" | "hidden";

export type IssueRequestAttachment = {
  id: string;
  issue_request_id: string;
  attachment_type: IssueRequestAttachmentType;
  evidence_type: IssueRequestEvidenceType;
  replaces_evidence_id: string | null;
  file_name: string;
  content_type: string;
  size_bytes: number;
  status: IssueRequestAttachmentStatus;
  visibility: IssueRequestAttachmentVisibility;
  review_reason: string | null;
  public_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
  allowed_actions: EvidenceAction[];
};

export type IssueRequestAttachmentModerator = IssueRequestAttachment & {
  uploader_user_id: string;
  reviewed_by_user_id: string | null;
  removal_reason_code: IssueRequestEvidenceReasonCode | null;
  removed_at: string | null;
  removed_by_user_id: string | null;
  internal_reason: string | null;
  storage_cleanup_status: IssueRequestStorageCleanupStatus;
};

export type IssueRequestAttachmentUpload = {
  upload_url: string;
  method: "PUT";
  headers: Record<string, string>;
  storage_key: string;
  expires_in_seconds: number;
};

export type IssueRequestAttachmentUploadProgress = {
  fileName: string;
  fileIndex: number;
  fileCount: number;
  phase: "preparing" | "uploading" | "fallback" | "saving";
  loadedBytes: number;
  totalBytes: number;
  percent: number;
};

type IssueRequestAttachmentUploadOptions = {
  evidenceType?: IssueRequestEvidenceType;
  fileIndex?: number;
  fileCount?: number;
  onProgress?: (progress: IssueRequestAttachmentUploadProgress) => void;
};

export type IssueRequestCreatePayload = {
  title: string;
  description: string;
  topic: string;
  room_type?: RoomType;
  room_intent?: RoomIntent;
  issue_type?: IssueType | null;
  short_summary?: string | null;
  urgency_level?: IssueUrgencyLevel | null;
  why_now?: string | null;
  public_interest_reason?: string | null;
  ownership_mode: IssueOwnershipMode;
  comments_policy?: IssueCommentPolicy | null;
  evidence_policy?: IssueEvidencePolicy | null;
  clips_policy?: IssueClipPolicy | null;
  creator_identity_policy?: IssueCreatorIdentityPolicy | null;
  affected_groups?: AffectedGroup[] | null;
  affected_scope?: string | null;
  impact_started_at?: string | null;
  is_recurring?: boolean | null;
  responsible_parties?: string[] | null;
  prior_complaint_reference?: string | null;
  official_document_note?: string | null;
  desired_outcomes?: DesiredOutcome[] | null;
  first_public_action?: string | null;
  supporting_links?: string[] | null;
  scope: string;
  state?: string | null;
  district?: string | null;
  location?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  evidence_note: string;
  show_creator_name: boolean;
  requested_help_types: string[];
};

export async function createIssueRequest(
  payload: IssueRequestCreatePayload,
  getToken: GetToken,
) {
  const response = await croxApiFetch("/api/v1/issue-requests", {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room request could not be submitted."),
    );
  }

  return (await response.json()) as IssueRequest;
}

export async function listMyIssueRequests(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/issue-requests/mine", {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room requests could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequest[];
}

export async function getIssueRequest(issueRequestId: string, getToken: GetToken) {
  const response = await croxApiFetch(`/api/v1/issue-requests/${issueRequestId}`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room request could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequest;
}

export async function updateIssueRequest(
  issueRequestId: string,
  payload: IssueRequestCreatePayload,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issue-requests/${issueRequestId}`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room request could not be updated."),
    );
  }

  return (await response.json()) as IssueRequest;
}

export async function deleteIssueRequest(
  issueRequestId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issue-requests/${issueRequestId}`, {
    method: "DELETE",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Room request could not be deleted."),
    );
  }
}

export async function uploadIssueRequestAttachment(
  issueRequestId: string,
  file: File,
  getToken: GetToken,
  options: IssueRequestAttachmentUploadOptions = {},
) {
  const contentType = file.type || "application/octet-stream";
  const fileIndex = options.fileIndex ?? 1;
  const fileCount = options.fileCount ?? 1;
  const reportProgress = (
    phase: IssueRequestAttachmentUploadProgress["phase"],
    loadedBytes: number,
    totalBytes = file.size,
  ) => {
    options.onProgress?.({
      fileName: file.name,
      fileIndex,
      fileCount,
      phase,
      loadedBytes,
      totalBytes,
      percent:
        totalBytes > 0
          ? Math.min(100, Math.round((loadedBytes / totalBytes) * 100))
          : 0,
    });
  };

  reportProgress("preparing", 0);
  const upload = await createIssueRequestAttachmentUploadUrl(
    issueRequestId,
    {
      file_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
      attachment_type: attachmentTypeForFile(file),
    },
    getToken,
  );
  reportProgress("uploading", 0);
  const uploadResponse = await uploadFileWithProgress({
    url: upload.upload_url,
    method: upload.method,
    headers: upload.headers,
    body: file,
    onProgress: (loadedBytes, totalBytes) =>
      reportProgress("uploading", loadedBytes, totalBytes),
  }).catch(() => null);

  if (!uploadResponse?.ok) {
    reportProgress("fallback", 0);
    return uploadIssueRequestAttachmentThroughBackend(
      issueRequestId,
      file,
      getToken,
      {
        ...options,
        onProgress: (progress) => {
          options.onProgress?.({ ...progress, phase: "fallback" });
        },
      },
    );
  }

  reportProgress("saving", file.size);
  return createIssueRequestAttachment(
    issueRequestId,
    {
      file_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
      attachment_type: attachmentTypeForFile(file),
      evidence_type: options.evidenceType ?? "other",
      storage_key: upload.storage_key,
    },
    getToken,
  );
}

export async function uploadIssueRequestAttachmentReplacement(
  issueRequestId: string,
  attachmentId: string,
  file: File,
  evidenceType: IssueRequestEvidenceType,
  getToken: GetToken,
  options: IssueRequestAttachmentUploadOptions = {},
) {
  const contentType = file.type || "application/octet-stream";
  const upload = await createIssueRequestAttachmentUploadUrl(
    issueRequestId,
    {
      file_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
      attachment_type: attachmentTypeForFile(file),
    },
    getToken,
  );

  const uploadResponse = await uploadFileWithProgress({
    url: upload.upload_url,
    method: upload.method,
    headers: upload.headers,
    body: file,
    onProgress: (loadedBytes, totalBytes) => {
      options.onProgress?.({
        fileName: file.name,
        fileIndex: options.fileIndex ?? 1,
        fileCount: options.fileCount ?? 1,
        phase: "uploading",
        loadedBytes,
        totalBytes,
        percent:
          totalBytes > 0
            ? Math.min(100, Math.round((loadedBytes / totalBytes) * 100))
            : 0,
      });
    },
  });

  if (!uploadResponse.ok) {
    throw new Error(uploadResponse.errorMessage ?? "Replacement evidence could not be uploaded.");
  }

  return createIssueRequestAttachmentReplacement(
    issueRequestId,
    attachmentId,
    {
      attachment_type: attachmentTypeForFile(file),
      evidence_type: evidenceType,
      file_name: file.name,
      content_type: contentType,
      size_bytes: file.size,
      storage_key: upload.storage_key,
    },
    getToken,
  );
}

async function uploadIssueRequestAttachmentThroughBackend(
  issueRequestId: string,
  file: File,
  getToken: GetToken,
  options: IssueRequestAttachmentUploadOptions = {},
) {
  const token = await getToken();
  const searchParams = new URLSearchParams({ file_name: file.name });
  const headers: Record<string, string> = {
    "Content-Type": file.type || "application/octet-stream",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await uploadFileWithProgress({
    url: croxApiUrl(
      `/api/v1/issue-requests/${issueRequestId}/attachments/upload?${searchParams}`,
    ),
    method: "POST",
    headers,
    body: file,
    onProgress: (loadedBytes, totalBytes) => {
      options.onProgress?.({
        fileName: file.name,
        fileIndex: options.fileIndex ?? 1,
        fileCount: options.fileCount ?? 1,
        phase: "fallback",
        loadedBytes,
        totalBytes,
        percent:
          totalBytes > 0
            ? Math.min(100, Math.round((loadedBytes / totalBytes) * 100))
            : 0,
      });
    },
  });

  if (!response.ok) {
    throw new Error(response.errorMessage ?? "Attachment could not be uploaded.");
  }

  return response.body as IssueRequestAttachment;
}

export async function createIssueRequestAttachmentUploadUrl(
  issueRequestId: string,
  payload: {
    file_name: string;
    content_type: string;
    size_bytes: number;
    attachment_type: IssueRequestAttachmentType;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/upload-url`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Attachment upload could not be prepared."),
    );
  }

  return (await response.json()) as IssueRequestAttachmentUpload;
}

export async function createIssueRequestAttachment(
  issueRequestId: string,
  payload: {
    attachment_type: IssueRequestAttachmentType;
    evidence_type?: IssueRequestEvidenceType;
    file_name: string;
    content_type: string;
    size_bytes: number;
    storage_key: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Attachment could not be saved."),
    );
  }

  return (await response.json()) as IssueRequestAttachment;
}

export async function updateIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    evidence_type: IssueRequestEvidenceType;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence could not be updated.");
  }

  return (await response.json()) as IssueRequestAttachment;
}

export async function cancelIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}`,
    {
      method: "DELETE",
      getToken,
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence could not be cancelled.");
  }
}

export async function createIssueRequestAttachmentReplacement(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    attachment_type: IssueRequestAttachmentType;
    evidence_type: IssueRequestEvidenceType;
    file_name: string;
    content_type: string;
    size_bytes: number;
    storage_key: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/replacement`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Replacement evidence could not be saved.");
  }

  return (await response.json()) as IssueRequestAttachment;
}

export async function requestIssueRequestAttachmentRemoval(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    reason_code: IssueRequestEvidenceReasonCode;
    public_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/request-removal`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence removal could not be requested.");
  }

  return (await response.json()) as IssueRequestAttachment;
}

export async function listIssueRequestAttachments(
  issueRequestId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments`,
    {
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Attachments could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequestAttachment[];
}

function attachmentTypeForFile(file: File): IssueRequestAttachmentType {
  if (file.type.startsWith("image/")) return "image";
  if (file.type.startsWith("video/")) return "video";
  if (file.type.startsWith("audio/")) return "audio";
  if (
    file.type === "application/pdf" ||
    file.type === "text/plain" ||
    file.type === "text/csv" ||
    file.type === "application/msword" ||
    file.type ===
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
  ) {
    return "document";
  }
  return "other";
}

function uploadFileWithProgress({
  url,
  method,
  headers,
  body,
  onProgress,
}: {
  url: string;
  method: string;
  headers: Record<string, string>;
  body: File;
  onProgress?: (loadedBytes: number, totalBytes: number) => void;
}) {
  return new Promise<{ ok: boolean; status: number; body?: unknown; errorMessage?: string }>(
    (resolve, reject) => {
      const request = new XMLHttpRequest();

      request.open(method, url);
      Object.entries(headers).forEach(([key, value]) => {
        request.setRequestHeader(key, value);
      });

      request.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          onProgress?.(event.loaded, event.total);
        }
      };
      request.onerror = () => reject(new Error("Network error during upload."));
      request.ontimeout = () => reject(new Error("Upload timed out."));
      request.onload = () => {
        let responseBody: unknown;
        try {
          responseBody = request.responseText ? JSON.parse(request.responseText) : undefined;
        } catch {
          responseBody = undefined;
        }

        if (request.status >= 200 && request.status < 300) {
          onProgress?.(body.size, body.size);
          resolve({ ok: true, status: request.status, body: responseBody });
          return;
        }

        const detail =
          responseBody &&
          typeof responseBody === "object" &&
          "detail" in responseBody &&
          typeof responseBody.detail === "string"
            ? responseBody.detail
            : undefined;
        resolve({
          ok: false,
          status: request.status,
          errorMessage: detail,
        });
      };

      request.send(body);
    },
  );
}

export async function createIssueRequestAttachmentDownloadUrl(
  issueRequestId: string,
  attachmentId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/download-url`,
    {
      method: "POST",
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Attachment could not be opened."),
    );
  }

  return (await response.json()) as {
    download_url: string;
    expires_in_seconds: number;
  };
}

export async function reviewIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    status: Extract<IssueRequestAttachmentStatus, "approved" | "rejected">;
    review_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/review`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence review could not be saved.");
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function hideIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    reason_code: IssueRequestEvidenceReasonCode;
    internal_reason: string;
    public_reason?: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/hide`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence could not be hidden.");
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function denyIssueRequestAttachmentRemoval(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    public_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/deny-removal`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(
      response,
      "Evidence removal decision could not be saved.",
    );
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function approveIssueRequestAttachmentRemoval(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    reason_code: IssueRequestEvidenceReasonCode;
    public_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/approve-removal`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(
      response,
      "Evidence removal decision could not be saved.",
    );
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function restoreIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    internal_reason: string;
    public_reason?: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/restore`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence could not be restored.");
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function forceRemoveIssueRequestAttachment(
  issueRequestId: string,
  attachmentId: string,
  payload: {
    reason_code: IssueRequestEvidenceReasonCode;
    internal_reason: string;
    public_reason?: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/attachments/${attachmentId}/force-remove`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw await issueRequestApiError(response, "Evidence could not be force removed.");
  }

  return (await response.json()) as IssueRequestAttachmentModerator;
}

export async function listIssueRequestReviewQueue(
  getToken: GetToken,
  params: ReviewQueueParams = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  if (params.search?.trim()) {
    searchParams.set("search", params.search.trim());
  }

  if (params.assignedTo && params.assignedTo !== "all") {
    searchParams.set("assigned_to", params.assignedTo);
  }

  if (params.topic?.trim()) {
    searchParams.set("topic", params.topic.trim().toLowerCase());
  }

  if (params.scope?.trim()) {
    searchParams.set("scope", params.scope.trim());
  }

  if (params.createdAfter) {
    searchParams.set("created_after", params.createdAfter);
  }

  if (params.duplicateCheckStatus) {
    searchParams.set("duplicate_check_status", params.duplicateCheckStatus);
  }

  const response = await croxApiFetch(`/api/v1/issue-requests/review-queue?${searchParams}`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Review queue could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequestPage;
}

export async function listIssueRequestReviewers(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/issue-requests/reviewers", {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Reviewers could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequestReviewer[];
}

export async function assignIssueRequestReviewer(
  issueRequestId: string,
  assignedReviewerUserId: string | null,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/issue-requests/${issueRequestId}/assignment`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify({
        assigned_reviewer_user_id: assignedReviewerUserId,
      }),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Reviewer assignment could not be saved."),
    );
  }

  return (await response.json()) as IssueRequest;
}

export async function reviewIssueRequest(
  issueRequestId: string,
  payload: {
    status: Exclude<IssueRequestStatus, "submitted">;
    review_reason: string;
    approved_help_types?: string[];
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/issue-requests/${issueRequestId}/review`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Issue request review could not be saved."),
    );
  }

  return (await response.json()) as IssueRequest;
}
