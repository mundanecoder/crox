import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";
import type { CroxPlatformRole } from "@/lib/crox-permissions";

type GetToken = () => Promise<string | null>;

export type IssueRequestStatus = "submitted" | "approved" | "rejected";
export type DuplicateCheckStatus = "not_checked" | "clear" | "possible_duplicate";
export type AssignedToFilter = "all" | "me" | "unassigned";

export type IssueRequest = {
  id: string;
  creator_user_id: string;
  title: string;
  description: string;
  topic: string;
  scope: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  evidence_note: string;
  duplicate_check_status: DuplicateCheckStatus;
  possible_duplicate_issue_request_id: string | null;
  status: IssueRequestStatus;
  reviewed_by_user_id: string | null;
  assigned_reviewer_user_id: string | null;
  review_reason: string | null;
  reviewed_at: string | null;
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

export type IssueRequestCreatePayload = {
  title: string;
  description: string;
  topic: string;
  scope: string;
  location: string;
  latitude: number;
  longitude: number;
  evidence_note: string;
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
      await croxApiErrorMessage(response, "Issue request could not be submitted."),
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
      await croxApiErrorMessage(response, "Issue requests could not be loaded."),
    );
  }

  return (await response.json()) as IssueRequest[];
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
  payload: { status: Exclude<IssueRequestStatus, "submitted">; review_reason: string },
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
