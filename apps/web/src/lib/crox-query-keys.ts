import type { ReviewQueueParams } from "@/lib/crox-issue-requests";
import type { NewsFilters } from "@/lib/crox-news";

export const croxQueryKeys = {
  all: ["crox"] as const,
  issues: {
    all: ["crox", "issues"] as const,
    list: () => ["crox", "issues", "list"] as const,
  },
  issueRequests: {
    all: ["crox", "issue-requests"] as const,
    mine: () => ["crox", "issue-requests", "mine"] as const,
    detail: (issueRequestId: string) =>
      ["crox", "issue-requests", "detail", issueRequestId] as const,
    attachments: (issueRequestId: string) =>
      ["crox", "issue-requests", "attachments", issueRequestId] as const,
    reviewQueue: (params: ReviewQueueParams) =>
      [
        "crox",
        "issue-requests",
        "review-queue",
        normalizeReviewQueueParams(params),
      ] as const,
    reviewers: () => ["crox", "issue-requests", "reviewers"] as const,
  },
  news: {
    all: ["news"] as const,
    list: (filters: NewsFilters) =>
      [
        "news",
        "list",
        {
          district: normalizeKeyPart(filters.district),
          limit: filters.limit ?? null,
          query: normalizeKeyPart(filters.query),
          scope: filters.scope,
          state: normalizeKeyPart(filters.state),
        },
      ] as const,
  },
  participation: {
    me: () => ["crox", "participation", "me"] as const,
  },
};

function normalizeReviewQueueParams(params: ReviewQueueParams) {
  return {
    assignedTo: params.assignedTo ?? "all",
    duplicateCheckStatus: params.duplicateCheckStatus ?? null,
    createdAfter: params.createdAfter ?? null,
    limit: params.limit ?? 25,
    offset: params.offset ?? 0,
    search: params.search?.trim() ?? "",
    scope: params.scope?.trim() ?? "",
    topic: params.topic?.trim() ?? "",
  };
}

function normalizeKeyPart(value: string | undefined) {
  const trimmed = value?.trim();
  return trimmed ? trimmed : null;
}
