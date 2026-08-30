import {
  croxApiErrorMessage,
  croxApiFetch,
  croxPublicApiFetch,
} from "@/lib/crox-api";

export type NewsScope = "world" | "india" | "state" | "district";

export type NewsItem = {
  id: string;
  title: string;
  url: string;
  source_name: string;
  source_url: string | null;
  image_url: string | null;
  published_at: string | null;
  summary: string;
  category: string;
  geography_level: string;
  detected_state: string | null;
  detected_district: string | null;
  topics: string[];
  civic_relevance: number;
  classification_summary: string;
  detailed_summary: string;
  classification_status: string;
  stored_at: string | null;
};

export type NewsFeed = {
  scope: NewsScope;
  query: string;
  state: string | null;
  district: string | null;
  items: NewsItem[];
};

export type NewsIngestResponse = NewsFeed & {
  fetched_count: number;
  ingested_count: number;
};

export type NewsFilters = {
  scope: NewsScope;
  query?: string;
  state?: string;
  district?: string;
  limit?: number;
};

export async function listNews(filters: NewsFilters) {
  const searchParams = new URLSearchParams({
    scope: filters.scope,
    limit: String(filters.limit ?? 12),
  });

  if (filters.query?.trim()) searchParams.set("query", filters.query.trim());
  if (filters.state?.trim()) searchParams.set("state", filters.state.trim());
  if (filters.district?.trim()) {
    searchParams.set("district", filters.district.trim());
  }

  const response = await croxPublicApiFetch(`/api/v1/news?${searchParams}`);

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Latest news could not be loaded."),
    );
  }

  return (await response.json()) as NewsFeed;
}

export async function ingestNews(
  filters: NewsFilters,
  getToken: () => Promise<string | null>,
) {
  const response = await croxApiFetch("/api/v1/news/ingest", {
    method: "POST",
    getToken,
    body: JSON.stringify({
      scope: filters.scope,
      query: filters.query,
      state: filters.state,
      district: filters.district,
      limit: filters.limit ?? 12,
    }),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Latest news could not be ingested."),
    );
  }

  return (await response.json()) as NewsIngestResponse;
}
