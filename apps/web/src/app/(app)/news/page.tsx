"use client";

/* eslint-disable @next/next/no-img-element */

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  useCallback,
  useDeferredValue,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  ingestNews,
  listNews,
  type NewsItem,
  type NewsScope,
} from "@/lib/crox-news";
import { can } from "@/lib/crox-permissions";
import { croxQueryKeys } from "@/lib/crox-query-keys";
import { cn } from "@/lib/utils";

const newsScopes = [
  { value: "india", label: "India" },
  { value: "state", label: "State" },
  { value: "district", label: "District" },
  { value: "world", label: "World" },
] satisfies Array<{ value: NewsScope; label: string }>;

const indianStates = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
  "Andaman and Nicobar Islands",
  "Chandigarh",
  "Dadra and Nagar Haveli and Daman and Diu",
  "Delhi",
  "Jammu and Kashmir",
  "Ladakh",
  "Lakshadweep",
  "Puducherry",
];

const topicChips = [
  "Public schools",
  "Public health",
  "Citizen grievances",
  "Roads and transport",
  "Water and flooding",
  "Sanitation and waste",
  "Public safety",
  "Government services",
  "Jobs and livelihoods",
  "Environment",
];

const newsListLimit = 80;
const scrapeLimitPerFilter = 10;

export default function NewsPage() {
  const { getToken } = useAuth();
  const { user } = useCurrentCroxUser();
  const topicRailRef = useRef<HTMLDivElement | null>(null);
  const [scope, setScope] = useState<NewsScope>("india");
  const [query, setQuery] = useState("");
  const deferredQuery = useDeferredValue(query);
  const [state, setState] = useState("Assam");
  const [district, setDistrict] = useState("Guwahati");
  const [selectedNewsId, setSelectedNewsId] = useState<string | null>(null);
  const [isIngesting, setIsIngesting] = useState(false);
  const [actionErrorMessage, setActionErrorMessage] = useState<string | null>(null);
  const [ingestMessage, setIngestMessage] = useState<string | null>(null);
  const [scrapeProgress, setScrapeProgress] = useState<{
    current: number;
    total: number;
    filter: string;
  } | null>(null);
  const canIngestNews = can(user, "moderation:review_issue_request");
  const queryClient = useQueryClient();

  const activeLocation = useMemo(() => {
    if (scope === "world") return "World";
    if (scope === "india") return "India";
    if (scope === "state") return state || "Select state";
    return [district, state].filter(Boolean).join(", ") || "Select district";
  }, [district, scope, state]);

  const newsFilters = useMemo(
    () => ({
      scope,
      query: deferredQuery,
      state: scope === "state" || scope === "district" ? state : undefined,
      district: scope === "district" ? district : undefined,
      limit: newsListLimit,
    }),
    [deferredQuery, district, scope, state],
  );

  const newsQuery = useQuery({
    queryKey: croxQueryKeys.news.list(newsFilters),
    queryFn: () => listNews(newsFilters),
    placeholderData: (previousData) => previousData,
  });

  const feed = newsQuery.data?.items ?? [];
  const isInitialLoading = newsQuery.isPending && !newsQuery.data;
  const queryErrorMessage =
    newsQuery.error instanceof Error
      ? newsQuery.error.message
      : newsQuery.error
        ? "Latest news could not be loaded."
        : null;
  const errorMessage = actionErrorMessage ?? queryErrorMessage;

  function clearNewsMessages() {
    setActionErrorMessage(null);
    setIngestMessage(null);
  }

  function updateScope(nextScope: NewsScope) {
    clearNewsMessages();
    setScope(nextScope);
  }

  function updateQuery(nextQuery: string) {
    clearNewsMessages();
    setQuery(nextQuery);
  }

  function updateState(nextState: string) {
    clearNewsMessages();
    setState(nextState);
  }

  function updateDistrict(nextDistrict: string) {
    clearNewsMessages();
    setDistrict(nextDistrict);
  }

  async function scrapeLatestNews() {
    setIsIngesting(true);
    setActionErrorMessage(null);
    setIngestMessage(null);
    setScrapeProgress(null);

    try {
      const filters = buildScrapeFilters(query);
      let fetchedCount = 0;
      let ingestedCount = 0;
      const mergedItems = new Map<string, NewsItem>();

      for (const [index, filterQuery] of filters.entries()) {
        setScrapeProgress({
          current: index + 1,
          total: filters.length,
          filter: filterQuery,
        });

        const response = await ingestNews(
          {
            scope,
            query: filterQuery,
            state: scope === "state" || scope === "district" ? state : undefined,
            district: scope === "district" ? district : undefined,
            limit: scrapeLimitPerFilter,
          },
          getToken,
        );

        fetchedCount += response.fetched_count;
        ingestedCount += response.ingested_count;
        response.items.forEach((item) => mergedItems.set(item.id, item));
      }

      const refreshedFeed = await queryClient.fetchQuery({
        queryKey: croxQueryKeys.news.list(newsFilters),
        queryFn: () => listNews(newsFilters),
        staleTime: 0,
      });
      refreshedFeed.items.forEach((item) => mergedItems.set(item.id, item));

      queryClient.setQueryData(croxQueryKeys.news.list(newsFilters), {
        ...refreshedFeed,
        items: Array.from(mergedItems.values()).slice(0, newsListLimit),
      });
      await queryClient.invalidateQueries({ queryKey: croxQueryKeys.news.all });
      setIngestMessage(
        `Ran ${filters.length} filters; fetched ${fetchedCount}; stored ${ingestedCount} new.`,
      );
    } catch (error) {
      setActionErrorMessage(
        error instanceof Error ? error.message : "Latest news could not be ingested.",
      );
    } finally {
      setIsIngesting(false);
      setScrapeProgress(null);
    }
  }

  function scrollTopicRail(direction: "left" | "right") {
    topicRailRef.current?.scrollBy({
      left: direction === "left" ? -220 : 220,
      behavior: "smooth",
    });
  }

  const visibleSelectedNewsId =
    selectedNewsId && feed.some((item) => item.id === selectedNewsId)
      ? selectedNewsId
      : null;

  function openNewsReader(newsId: string) {
    setSelectedNewsId(newsId);
    updateStoryUrl(newsId, "push");
  }

  function closeNewsReader() {
    setSelectedNewsId(null);
    updateStoryUrl(null, "replace");
  }

  useEffect(() => {
    function syncStoryFromUrl() {
      const storyId = new URL(window.location.href).searchParams.get("story");
      setSelectedNewsId(storyId);
    }

    syncStoryFromUrl();
    window.addEventListener("popstate", syncStoryFromUrl);
    return () => window.removeEventListener("popstate", syncStoryFromUrl);
  }, []);

  const updateActiveStory = useCallback((newsId: string) => {
    setSelectedNewsId(newsId);
    updateStoryUrl(newsId, "replace");
  }, []);

  return (
    <>
      <header className="sticky top-0 z-20 min-w-0 overflow-hidden border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              News and media
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              The fourth pillar, by the people.
            </h1>
            <p className="mt-1 max-w-2xl text-sm leading-6 text-muted-foreground">
              A live public-interest news layer for world, India, state and
              district updates. Moderators scrape, classify and store headlines
              into one stable structure before they appear here.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => {
                setActionErrorMessage(null);
                setIngestMessage(null);
                void newsQuery.refetch();
              }}
              disabled={newsQuery.isFetching || isIngesting}
              className="h-8"
            >
              <Icon
                icon={
                  newsQuery.isFetching
                    ? "material-symbols:progress-activity"
                    : "material-symbols:refresh-rounded"
                }
                className={cn("size-4", newsQuery.isFetching && "animate-spin")}
                aria-hidden="true"
              />
              Refresh
            </Button>
            {canIngestNews ? (
              <Button
                type="button"
                size="sm"
                onClick={() => void scrapeLatestNews()}
                disabled={newsQuery.isFetching || isIngesting}
                className="h-8"
              >
                <Icon
                  icon={
                    isIngesting
                      ? "material-symbols:progress-activity"
                      : "material-symbols:cloud-download-rounded"
                  }
                  className={cn("size-4", isIngesting && "animate-spin")}
                  aria-hidden="true"
                />
                Scrape filters
              </Button>
            ) : null}
          </div>
        </div>

        <div className="mt-4 flex max-w-full gap-1.5 overflow-x-auto rounded-xl bg-muted/20 p-1 ring-1 ring-border/20 dark:ring-white/8">
          {newsScopes.map((item) => (
            <button
              key={item.value}
              type="button"
              onClick={() => updateScope(item.value)}
              className={cn(
                "shrink-0 rounded-lg px-3 py-2 text-[11px] font-black transition",
                scope === item.value
                  ? "bg-brand text-primary-foreground"
                  : "text-muted-foreground hover:bg-background/70 hover:text-foreground",
              )}
            >
              {item.label}
            </button>
          ))}
        </div>
      </header>

      <section className="min-w-0 space-y-4 overflow-hidden px-4 py-5 pb-24">
        <section className="min-w-0 overflow-hidden rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="grid min-w-0 gap-3">
            <label className="grid min-w-0 gap-1.5">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Search topic
              </span>
              <div className="relative min-w-0 max-w-full">
                <Icon
                  icon="material-symbols:search-rounded"
                  className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
                  aria-hidden="true"
                />
                <input
                  value={query}
                  onChange={(event) => updateQuery(event.target.value)}
                  placeholder="Search public-interest news"
                  className="h-11 w-full min-w-0 max-w-full rounded-lg bg-background pl-9 pr-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </div>
            </label>

            <div className="grid min-w-0 gap-3 sm:grid-cols-2">
              {(scope === "state" || scope === "district") ? (
                <label className="grid gap-1.5">
                  <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    State / union territory
                  </span>
                  <select
                    value={state}
                    onChange={(event) => updateState(event.target.value)}
                    className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                  >
                    {indianStates.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </label>
              ) : null}

              {scope === "district" ? (
                <label className="grid gap-1.5">
                  <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    District or city
                  </span>
                  <input
                    value={district}
                    onChange={(event) => updateDistrict(event.target.value)}
                    placeholder="Example: Guwahati, Kamrup, Mumbai"
                    className="h-11 w-full rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                  />
                </label>
              ) : null}
            </div>

            <div className="flex min-h-12 min-w-0 max-w-full items-center gap-2 overflow-hidden px-1 py-1.5">
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => scrollTopicRail("left")}
                className="size-8 shrink-0 px-0"
                aria-label="Scroll topics left"
              >
                <Icon icon="material-symbols:chevron-left-rounded" className="size-4" aria-hidden="true" />
              </Button>
              <div
                ref={topicRailRef}
                className="flex w-0 min-w-0 flex-1 scroll-px-4 gap-2 overflow-x-auto px-3 py-1.5 [scrollbar-width:thin]"
              >
                {topicChips.map((topic) => (
                  <button
                    key={topic}
                    type="button"
                    onClick={() => updateQuery(topic)}
                    className={cn(
                      "min-w-fit shrink-0 rounded-full px-3 py-1.5 text-xs font-bold ring-1 transition",
                      query === topic
                        ? "bg-brand text-primary-foreground ring-brand"
                        : "bg-background text-muted-foreground ring-border/20 hover:text-foreground",
                    )}
                  >
                    {topic}
                  </button>
                ))}
              </div>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => scrollTopicRail("right")}
                className="size-8 shrink-0 px-0"
                aria-label="Scroll topics right"
              >
                <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
              </Button>
            </div>
          </div>
        </section>

        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-bold">Latest for {activeLocation}</h2>
            <p className="mt-0.5 text-xs text-muted-foreground">
              Headlines shown here are stored and classified for this filter.
            </p>
          </div>
          <span className="rounded-full bg-muted px-2.5 py-1 text-[11px] font-bold text-muted-foreground">
            {feed.length} items
          </span>
        </div>

        {ingestMessage ? (
          <section className="rounded-xl bg-brand/10 p-3 text-sm font-semibold text-brand ring-1 ring-brand/20">
            {ingestMessage}
          </section>
        ) : null}

        {scrapeProgress ? (
          <section className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <div className="flex items-center justify-between gap-3 text-xs font-bold text-muted-foreground">
              <span>
                Scraping {scrapeProgress.filter}
              </span>
              <span>
                {scrapeProgress.current}/{scrapeProgress.total}
              </span>
            </div>
            <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-background">
              <div
                className="h-full rounded-full bg-brand transition-all"
                style={{
                  width: `${Math.round(
                    (scrapeProgress.current / scrapeProgress.total) * 100,
                  )}%`,
                }}
              />
            </div>
          </section>
        ) : null}

        {errorMessage ? (
          <section className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => {
                  setActionErrorMessage(null);
                  void newsQuery.refetch();
                }}
                disabled={newsQuery.isFetching}
              >
                Retry
              </Button>
            </div>
          </section>
        ) : null}

        {isInitialLoading ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, index) => (
              <div
                key={index}
                className="h-36 animate-pulse rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8"
              />
            ))}
          </div>
        ) : null}

        {!isInitialLoading && !errorMessage && feed.length === 0 ? (
          <section className="rounded-xl bg-muted/18 p-5 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            No stored headlines found for this filter. Moderators can scrape
            latest news for this location and topic.
          </section>
        ) : null}

        {!isInitialLoading && feed.length > 0 ? (
          <div className="space-y-3">
            {feed.map((item) => (
              <NewsCard
                key={item.id}
                item={item}
                onOpen={() => openNewsReader(item.id)}
              />
            ))}
          </div>
        ) : null}
      </section>

      {visibleSelectedNewsId && feed.length > 0 ? (
        <NewsReader
          items={feed}
          selectedNewsId={visibleSelectedNewsId}
          onActiveStoryChange={updateActiveStory}
          onClose={closeNewsReader}
        />
      ) : null}
    </>
  );
}

function NewsCard({ item, onOpen }: { item: NewsItem; onOpen: () => void }) {
  const shortSummary = stripHtml(item.classification_summary || item.summary);

  return (
    <article className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 transition hover:bg-muted/28 dark:ring-white/8">
      {item.image_url ? (
        <button
          type="button"
          onClick={onOpen}
          className="block w-full text-left"
          aria-label={`Open ${item.title}`}
        >
          <NewsVisual item={item} />
        </button>
      ) : (
        <button
          type="button"
          onClick={onOpen}
          className="block w-full text-left"
          aria-label={`Open ${item.title}`}
        >
          <NewsVisual item={item} />
        </button>
      )}

      <div className="p-4">
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-muted-foreground">
          <span className="rounded-full bg-brand/10 px-2 py-1 text-[11px] font-black uppercase tracking-[0.08em] text-brand">
            {item.source_name}
          </span>
          <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold capitalize">
            {item.category.replace(/_/g, " ")}
          </span>
          <span className="rounded-full bg-muted px-2 py-1 text-[11px] font-bold">
            {item.civic_relevance}/100 civic
          </span>
          {item.published_at ? <span>{formatDate(item.published_at)}</span> : null}
        </div>
        <h3 className="mt-3 text-base font-black leading-6">
          <button
            type="button"
            onClick={onOpen}
            className="text-left transition hover:text-brand"
          >
            {item.title}
          </button>
        </h3>
        {shortSummary ? (
          <p className="mt-2 line-clamp-3 text-sm leading-6 text-muted-foreground">
            {shortSummary}
          </p>
        ) : null}
        <div className="mt-3 flex items-center justify-between gap-3">
          <span className="text-xs font-semibold capitalize text-muted-foreground">
            {[
              item.geography_level.replace(/_/g, " "),
              item.detected_district,
              item.detected_state,
            ]
              .filter(Boolean)
              .join(" · ")}
          </span>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={onOpen}
            className="h-7 px-2 text-xs font-black text-brand"
          >
            Open
            <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
          </Button>
        </div>
      </div>
    </article>
  );
}

function NewsReader({
  items,
  selectedNewsId,
  onActiveStoryChange,
  onClose,
}: {
  items: NewsItem[];
  selectedNewsId: string;
  onActiveStoryChange: (newsId: string) => void;
  onClose: () => void;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const itemRefs = useRef<Record<string, HTMLElement | null>>({});
  const [initialIndex] = useState(() =>
    Math.max(
      0,
      items.findIndex((item) => item.id === selectedNewsId),
    ),
  );
  const orderedItems = useMemo(() => {
    const boundedInitialIndex = Math.min(initialIndex, items.length - 1);
    if (boundedInitialIndex <= 0) return items;
    return [
      ...items.slice(boundedInitialIndex),
      ...items.slice(0, boundedInitialIndex),
    ];
  }, [initialIndex, items]);
  const activeIndex = Math.max(
    0,
    items.findIndex((item) => item.id === selectedNewsId),
  );

  const scrollToIndex = useCallback((nextIndex: number) => {
    const boundedIndex = Math.min(Math.max(nextIndex, 0), orderedItems.length - 1);
    const nextItem = orderedItems[boundedIndex];
    if (!nextItem) return;
    itemRefs.current[nextItem.id]?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  }, [orderedItems]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visibleEntry = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (!visibleEntry) return;

        const newsId = visibleEntry.target.getAttribute("data-news-id");
        if (!newsId) return;
        onActiveStoryChange(newsId);
      },
      {
        root: container,
        threshold: [0.58, 0.72, 0.86],
      },
    );

    Object.values(itemRefs.current).forEach((node) => {
      if (node) observer.observe(node);
    });

    return () => observer.disconnect();
  }, [orderedItems, onActiveStoryChange]);

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, []);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key === "ArrowDown" || event.key === "PageDown") {
        event.preventDefault();
        scrollToIndex(activeIndex + 1);
      }
      if (event.key === "ArrowUp" || event.key === "PageUp") {
        event.preventDefault();
        scrollToIndex(activeIndex - 1);
      }
    }

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeIndex, onClose, scrollToIndex]);

  return (
    <div
      className="fixed inset-0 z-50 bg-background"
      role="dialog"
      aria-modal="true"
      aria-label="News reader"
    >
      <div className="pointer-events-none fixed inset-x-0 top-0 z-20 border-b border-border/30 bg-background/86 px-3 py-2 backdrop-blur-xl dark:border-white/8">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[10px] font-black uppercase tracking-[0.18em] text-brand">
              News reader
            </p>
            <p className="truncate text-xs font-semibold text-muted-foreground">
              {activeIndex + 1} / {items.length} · Swipe or scroll for the next story
            </p>
          </div>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            onClick={onClose}
            className="pointer-events-auto size-9 shrink-0 px-0"
            aria-label="Close news reader"
          >
            <Icon icon="material-symbols:close-rounded" className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </div>

      <div
        ref={containerRef}
        className="h-dvh snap-y snap-mandatory overflow-y-auto overscroll-contain scroll-smooth bg-background [scrollbar-width:none]"
      >
        {orderedItems.map((item, index) => (
          <NewsReaderStory
            key={item.id}
            refCallback={(node) => {
              itemRefs.current[item.id] = node;
            }}
            item={item}
            index={index}
            displayIndex={items.findIndex((candidate) => candidate.id === item.id)}
            total={items.length}
            onNext={() => scrollToIndex(index + 1)}
            onPrevious={() => scrollToIndex(index - 1)}
          />
        ))}
      </div>
    </div>
  );
}

function NewsReaderStory({
  item,
  index,
  displayIndex,
  total,
  refCallback,
  onNext,
  onPrevious,
}: {
  item: NewsItem;
  index: number;
  displayIndex: number;
  total: number;
  refCallback: (node: HTMLElement | null) => void;
  onNext: () => void;
  onPrevious: () => void;
}) {
  const detail = getNewsDetail(item);
  const hasUsefulSummary = isUsefulNewsSummary(detail, item.title);
  const summaryPoints = buildSummaryPoints(detail, item.title);
  const hasImage = Boolean(item.image_url);
  const locationLabel = [
    item.geography_level.replace(/_/g, " "),
    item.detected_district,
    item.detected_state,
  ]
    .filter(Boolean)
    .join(" · ");
  const sourcePreview = buildSourcePreview(item, locationLabel);

  return (
    <article
      ref={refCallback}
      data-news-id={item.id}
      data-news-index={index}
      className="flex min-h-dvh snap-start flex-col px-4 pb-5 pt-16"
    >
      <div className="mx-auto flex h-[calc(100dvh-5.25rem)] w-full max-w-4xl flex-col overflow-hidden rounded-xl bg-muted/14 ring-1 ring-border/25 dark:ring-white/8">
        <div
          className={cn(
            "grid min-h-0 flex-1",
            hasImage
              ? "lg:grid-cols-[minmax(0,1.02fr)_minmax(22rem,0.98fr)]"
              : "lg:grid-cols-1",
          )}
        >
          <div
            className={cn(
              "min-h-0 border-b border-border/25 bg-background/40 dark:border-white/8",
              hasImage && "lg:border-b-0 lg:border-r",
            )}
          >
            <NewsVisual
              item={item}
              className={cn(
                "rounded-none",
                hasImage ? "h-[34vh] min-h-56 lg:h-full" : "h-44 sm:h-52",
              )}
            />
          </div>

          <div
            className={cn(
              "flex min-h-0 flex-col overflow-hidden p-4 sm:p-5",
              !hasImage && "mx-auto w-full max-w-3xl",
            )}
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-brand/10 px-2.5 py-1 text-[10px] font-black uppercase tracking-[0.1em] text-brand">
                {item.source_name}
              </span>
              <span className="rounded-full bg-muted px-2.5 py-1 text-[10px] font-bold capitalize text-muted-foreground">
                {item.category.replace(/_/g, " ")}
              </span>
              <span className="rounded-full bg-muted px-2.5 py-1 text-[10px] font-bold text-muted-foreground">
                {item.civic_relevance}/100 civic
              </span>
            </div>

            <h2 className="mt-4 font-serif text-2xl font-semibold leading-8 sm:text-3xl sm:leading-9">
              {item.title}
            </h2>

            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs font-semibold capitalize text-muted-foreground">
              {item.published_at ? <span>{formatDate(item.published_at)}</span> : null}
              {item.published_at && locationLabel ? <span>·</span> : null}
              {locationLabel ? <span>{locationLabel}</span> : null}
            </div>

            <div className="mt-5 min-h-0 flex-1 overflow-y-auto overscroll-contain pr-1 [scrollbar-width:thin]">
              {hasUsefulSummary ? (
                <section className="space-y-2">
                  <p className="text-[10px] font-black uppercase tracking-[0.16em] text-brand">
                    Source summary
                  </p>
                  <p className="text-base leading-7 text-foreground/90">
                    {detail}
                  </p>
                </section>
              ) : (
                <section className="rounded-lg bg-background/70 p-4 ring-1 ring-border/20">
                  <p className="text-[10px] font-black uppercase tracking-[0.16em] text-brand">
                    Source preview
                  </p>
                  <p className="mt-2 text-sm leading-6 text-foreground/85">
                    {sourcePreview}
                  </p>
                  <p className="mt-2 text-xs leading-5 text-muted-foreground">
                    Crox could not extract a reliable full summary from this
                    source yet. Open the original report for the complete story.
                  </p>
                </section>
              )}

              {summaryPoints.length > 1 ? (
                <ul className="mt-5 space-y-3 text-sm leading-6 text-muted-foreground">
                  {summaryPoints.map((point) => (
                    <li key={point} className="flex gap-2">
                      <span className="mt-2 size-1.5 shrink-0 rounded-full bg-brand" />
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              ) : null}

              {item.topics.length > 0 ? (
                <div className="mt-5 flex flex-wrap gap-2 pb-1">
                  {item.topics.slice(0, 5).map((topic) => (
                    <span
                      key={topic}
                      className="rounded-full bg-background/70 px-2.5 py-1 text-[11px] font-bold capitalize text-muted-foreground ring-1 ring-border/20"
                    >
                      {topic.replace(/_/g, " ")}
                    </span>
                  ))}
                </div>
              ) : null}
            </div>

            <div className="mt-4 flex shrink-0 flex-wrap items-center justify-between gap-3 border-t border-border/25 pt-4 dark:border-white/8">
              <div className="text-xs font-semibold text-muted-foreground">
                Story {displayIndex + 1} of {total}
              </div>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={onPrevious}
                  disabled={index === 0}
                  className="size-8 px-0"
                  aria-label="Previous story"
                >
                  <Icon icon="material-symbols:keyboard-arrow-up-rounded" className="size-4" aria-hidden="true" />
                </Button>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={onNext}
                  disabled={index === total - 1}
                  className="size-8 px-0"
                  aria-label="Next story"
                >
                  <Icon icon="material-symbols:keyboard-arrow-down-rounded" className="size-4" aria-hidden="true" />
                </Button>
                <a
                  href={item.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex h-8 items-center gap-1 rounded-md bg-brand px-3 text-xs font-black text-primary-foreground transition hover:bg-brand/90"
                >
                  Read source
                  <Icon icon="material-symbols:open-in-new-rounded" className="size-3.5" aria-hidden="true" />
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </article>
  );
}

function NewsVisual({
  item,
  className,
}: {
  item: NewsItem;
  className?: string;
}) {
  if (item.image_url) {
    return (
      <img
        src={item.image_url}
        alt=""
        className={cn("h-52 w-full object-cover", className)}
        loading="lazy"
      />
    );
  }

  return (
    <div
      className={cn(
        "flex h-52 w-full items-end bg-[linear-gradient(135deg,rgba(10,10,11,0.98),rgba(24,24,27,0.92))] p-4",
        className,
      )}
    >
      <div className="w-full">
        <div className="mb-3 flex items-center justify-between gap-3">
          <div className="inline-flex size-9 items-center justify-center rounded-lg bg-brand/10 ring-1 ring-brand/20">
            <Icon icon={categoryIcon(item.category)} className="size-5 text-brand" aria-hidden="true" />
          </div>
          <span className="rounded-full bg-white/5 px-2.5 py-1 text-[10px] font-bold text-muted-foreground ring-1 ring-white/10">
            No image from source
          </span>
        </div>
        <p className="text-xs font-black uppercase tracking-[0.18em] text-brand">
          {item.source_name}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-white/5 px-2 py-1 text-[10px] font-bold uppercase tracking-[0.08em] text-muted-foreground ring-1 ring-white/10">
            {item.category.replace(/_/g, " ")}
          </span>
          {item.detected_state ? (
            <span className="rounded-full bg-white/5 px-2 py-1 text-[10px] font-bold text-muted-foreground ring-1 ring-white/10">
              {item.detected_state}
            </span>
          ) : null}
        </div>
        <p className="mt-3 line-clamp-2 max-w-2xl font-serif text-xl font-semibold leading-6 text-foreground">
          {item.title}
        </p>
      </div>
    </div>
  );
}

function categoryIcon(category: string) {
  const icons: Record<string, string> = {
    education: "material-symbols:school-outline-rounded",
    health: "material-symbols:local-hospital-outline-rounded",
    grievances: "material-symbols:forum-outline-rounded",
    roads: "material-symbols:add-road-rounded",
    floods: "material-symbols:water-damage-outline-rounded",
    sanitation: "material-symbols:cleaning-services-outline-rounded",
    safety: "material-symbols:shield-outline-rounded",
    governance: "material-symbols:account-balance-outline-rounded",
    jobs: "material-symbols:work-outline-rounded",
    environment: "material-symbols:eco-outline-rounded",
  };
  return icons[category] ?? "material-symbols:newspaper-rounded";
}

function getNewsDetail(item: NewsItem) {
  return stripHtml(
    item.detailed_summary ||
      item.classification_summary ||
      item.summary ||
      "",
  );
}

function isUsefulNewsSummary(detail: string, title: string) {
  const normalizedDetail = detail.toLowerCase().replace(/\W+/g, " ").trim();
  const normalizedTitle = title.toLowerCase().replace(/\W+/g, " ").trim();
  return normalizedDetail.length >= 80 && normalizedDetail !== normalizedTitle;
}

function buildSourcePreview(item: NewsItem, locationLabel: string) {
  const category = item.category.replace(/_/g, " ");
  const location = locationLabel ? ` in ${locationLabel}` : "";
  return `Linked report from ${item.source_name} about ${item.title}${location}. Crox has classified it under ${category} with a ${item.civic_relevance}/100 civic relevance score.`;
}

function stripHtml(value: string) {
  const parser = new DOMParser();
  const decoded = parser.parseFromString(value, "text/html").documentElement
    .textContent ?? value;
  return decoded
    .replace(/<[^>]*>/g, " ")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/\b(?:href|target|rel)=\S+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildScrapeFilters(activeQuery: string) {
  const filters = new Map<string, string>();
  [activeQuery.trim(), ...topicChips]
    .map((item) => item.trim())
    .filter(Boolean)
    .forEach((item) => filters.set(item.toLowerCase(), item));
  return Array.from(filters.values());
}

function buildSummaryPoints(detail: string, title: string) {
  if (!isUsefulNewsSummary(detail, title)) return [];

  const sentences = detail
    .split(/(?<=[.!?])\s+/)
    .map((sentence) => sentence.trim())
    .filter((sentence) => sentence.length > 0);

  return sentences.slice(0, 4);
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function updateStoryUrl(newsId: string | null, mode: "push" | "replace") {
  if (typeof window === "undefined") return;

  const url = new URL(window.location.href);
  if (newsId) {
    url.searchParams.set("story", newsId);
  } else {
    url.searchParams.delete("story");
  }

  const nextUrl = `${url.pathname}${url.search}${url.hash}`;
  if (mode === "push") {
    window.history.pushState({ newsStoryId: newsId }, "", nextUrl);
    return;
  }
  window.history.replaceState({ newsStoryId: newsId }, "", nextUrl);
}
