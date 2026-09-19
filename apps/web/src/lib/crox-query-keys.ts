import type { NewsFilters } from "@/lib/crox-news";

export const croxQueryKeys = {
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
};

function normalizeKeyPart(value: string | undefined) {
  const trimmed = value?.trim();
  return trimmed ? trimmed : null;
}
