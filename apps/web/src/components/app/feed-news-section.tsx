"use client";

/* eslint-disable @next/next/no-img-element */

import {
  Bell,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Newspaper,
  X,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { PreviewableImage } from "@/components/app/image-preview-dialog";
import { listNews, type NewsItem, type NewsScope } from "@/lib/crox-news";
import { croxQueryKeys } from "@/lib/crox-query-keys";
import { cn } from "@/lib/utils";

const storageKey = "crox.feed.news.preferences.v1";

const newsTopics = [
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

const indianStates = [
  "Assam",
  "Delhi",
  "Maharashtra",
  "Karnataka",
  "West Bengal",
  "Tamil Nadu",
  "Telangana",
  "Kerala",
  "Uttar Pradesh",
  "Bihar",
  "Rajasthan",
  "Gujarat",
];

type NewsPreference = {
  enabled: boolean;
  scope: NewsScope;
  state: string;
  district: string;
  topic: string;
};

const defaultPreference: NewsPreference = {
  enabled: true,
  scope: "india",
  state: "Assam",
  district: "Guwahati",
  topic: "",
};

function readStoredPreference() {
  if (typeof window === "undefined") return defaultPreference;
  const stored = window.localStorage.getItem(storageKey);
  if (!stored) return defaultPreference;
  try {
    return { ...defaultPreference, ...JSON.parse(stored) } as NewsPreference;
  } catch {
    window.localStorage.removeItem(storageKey);
    return defaultPreference;
  }
}

export function FeedNewsSection() {
  const topicRailRef = useRef<HTMLDivElement | null>(null);
  const [preference, setPreference] = useState<NewsPreference>(readStoredPreference);
  const [selectedNewsId, setSelectedNewsId] = useState<string | null>(null);
  const [isOpen, setIsOpen] = useState(true);

  const activeLocation = useMemo(() => {
    if (preference.scope === "world") return "World";
    if (preference.scope === "india") return "India";
    if (preference.scope === "state") return preference.state || "Select state";
    return [preference.district, preference.state].filter(Boolean).join(", ");
  }, [preference]);

  const newsFilters = useMemo(
    () => ({
      scope: preference.scope,
      query: preference.topic,
      state:
        preference.scope === "state" || preference.scope === "district"
          ? preference.state
          : undefined,
      district:
        preference.scope === "district" ? preference.district : undefined,
      limit: 6,
    }),
    [preference],
  );

  const newsQuery = useQuery({
    queryKey: croxQueryKeys.news.list(newsFilters),
    queryFn: () => listNews(newsFilters),
    enabled: preference.enabled,
    placeholderData: (previousData) => previousData,
  });
  const items = newsQuery.data?.items ?? [];
  const isLoading = newsQuery.isPending && preference.enabled;
  const errorMessage =
    newsQuery.error instanceof Error
      ? newsQuery.error.message
      : newsQuery.error
        ? "News could not be loaded."
        : null;

  useEffect(() => {
    window.localStorage.setItem(storageKey, JSON.stringify(preference));
  }, [preference]);

  function updatePreference(next: Partial<NewsPreference>) {
    if (next.enabled === false) setSelectedNewsId(null);
    setPreference((current) => ({ ...current, ...next }));
  }

  function scrollTopics(direction: "left" | "right") {
    topicRailRef.current?.scrollBy({
      left: direction === "left" ? -220 : 220,
      behavior: "smooth",
    });
  }

  if (!preference.enabled) {
    return (
      <section className="border-b border-border/35 bg-background px-4 py-4 dark:border-white/8">
        <button
          type="button"
          onClick={() => updatePreference({ enabled: true })}
          className="flex w-full items-center justify-between rounded-xl bg-muted/18 p-4 text-left ring-1 ring-border/20 transition hover:bg-muted/28 dark:ring-white/8"
        >
          <span>
            <span className="flex items-center gap-2 text-sm font-bold">
              <Newspaper className="size-4 text-brand" aria-hidden="true" />
              News in feed is hidden
            </span>
            <span className="mt-1 block text-xs text-muted-foreground">
              Turn it on to see public-interest news alongside issue rooms.
            </span>
          </span>
          <span className="rounded-full bg-brand px-3 py-1.5 text-xs font-black text-primary-foreground">
            Show news
          </span>
        </button>
      </section>
    );
  }

  return (
    <section className="min-w-0 border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Newspaper className="size-4 text-brand" aria-hidden="true" />
            News for you
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            {activeLocation}
            {preference.topic ? ` · ${preference.topic}` : " · All civic topics"}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-1.5">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={() => setIsOpen((value) => !value)}
            className="h-8 px-2"
          >
            Filters
            <ChevronDown
              className={cn("size-3.5 transition", isOpen && "rotate-180")}
              aria-hidden="true"
            />
          </Button>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={() => updatePreference({ enabled: false })}
            className="h-8 px-2"
            aria-label="Hide news from feed"
          >
            <X className="size-3.5" aria-hidden="true" />
          </Button>
        </div>
      </div>

      {isOpen ? (
        <div className="mb-4 min-w-0 overflow-hidden rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <div className="grid min-w-0 gap-3 sm:grid-cols-3">
            <label className="grid gap-1.5">
              <span className="text-[10px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                Reach
              </span>
              <select
                value={preference.scope}
                onChange={(event) =>
                  updatePreference({ scope: event.target.value as NewsScope })
                }
                className="h-9 min-w-0 rounded-lg bg-background px-2.5 text-xs font-bold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                <option value="india">India</option>
                <option value="state">State</option>
                <option value="district">District</option>
                <option value="world">World</option>
              </select>
            </label>

            {preference.scope === "state" || preference.scope === "district" ? (
              <label className="grid gap-1.5">
                <span className="text-[10px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                  State
                </span>
                <select
                  value={preference.state}
                  onChange={(event) => updatePreference({ state: event.target.value })}
                  className="h-9 min-w-0 rounded-lg bg-background px-2.5 text-xs font-bold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                >
                  {indianStates.map((state) => (
                    <option key={state} value={state}>
                      {state}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}

            {preference.scope === "district" ? (
              <label className="grid gap-1.5">
                <span className="text-[10px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                  District / city
                </span>
                <input
                  value={preference.district}
                  onChange={(event) =>
                    updatePreference({ district: event.target.value })
                  }
                  className="h-9 min-w-0 rounded-lg bg-background px-2.5 text-xs font-bold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
                />
              </label>
            ) : null}
          </div>

          <div className="mt-3 flex min-h-12 min-w-0 items-center gap-2 overflow-hidden px-1 py-1.5">
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => scrollTopics("left")}
              className="size-8 shrink-0 px-0"
              aria-label="Scroll news topics left"
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
            </Button>
            <div
              ref={topicRailRef}
              className="flex w-0 min-w-0 flex-1 scroll-px-4 gap-2 overflow-x-auto px-3 py-1.5 [scrollbar-width:thin]"
            >
              <TopicChip
                label="All"
                active={!preference.topic}
                onClick={() => updatePreference({ topic: "" })}
              />
              {newsTopics.map((topic) => (
                <TopicChip
                  key={topic}
                  label={topic}
                  active={preference.topic === topic}
                  onClick={() => updatePreference({ topic })}
                />
              ))}
            </div>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => scrollTopics("right")}
              className="size-8 shrink-0 px-0"
              aria-label="Scroll news topics right"
            >
              <ChevronRight className="size-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
      ) : null}

      {errorMessage ? (
        <div className="rounded-xl bg-destructive/10 p-3 text-xs font-semibold text-destructive ring-1 ring-destructive/20">
          {errorMessage}
        </div>
      ) : null}

      {isLoading ? (
        <div className="grid gap-3">
          {Array.from({ length: 2 }).map((_, index) => (
            <div
              key={index}
              className="h-32 animate-pulse rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8"
            />
          ))}
        </div>
      ) : null}

      {!isLoading && !errorMessage && items.length === 0 ? (
        <div className="rounded-xl bg-muted/18 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          No stored news for this filter yet. Try India or another topic.
        </div>
      ) : null}

      {!isLoading && items.length > 0 ? (
        <div className="grid gap-3">
          {items.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setSelectedNewsId(item.id)}
              className="group grid min-w-0 grid-cols-[5.5rem_minmax(0,1fr)] overflow-hidden rounded-xl bg-muted/18 text-left ring-1 ring-border/20 transition hover:bg-muted/28 dark:ring-white/8"
            >
              <NewsThumb item={item} />
              <span className="min-w-0 p-3">
                <span className="flex flex-wrap items-center gap-1.5 text-[10px] font-black uppercase tracking-[0.1em] text-brand">
                  {item.source_name}
                  <span className="rounded-full bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">
                    {item.category.replace(/_/g, " ")}
                  </span>
                </span>
                <span className="mt-1 line-clamp-2 block text-sm font-black leading-5 group-hover:text-brand">
                  {item.title}
                </span>
                <span className="mt-1 line-clamp-2 block text-xs leading-5 text-muted-foreground">
                  {cleanText(item.classification_summary || item.summary)}
                </span>
              </span>
            </button>
          ))}
        </div>
      ) : null}

      {selectedNewsId ? (
        <NewsDetail
          items={items}
          selectedNewsId={selectedNewsId}
          onSelectedNewsChange={setSelectedNewsId}
          onClose={() => setSelectedNewsId(null)}
        />
      ) : null}
    </section>
  );
}

function TopicChip({
  label,
  active,
  onClick,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "min-w-fit shrink-0 rounded-full px-3 py-1.5 text-xs font-bold ring-1 transition",
        active
          ? "bg-brand text-primary-foreground ring-brand"
          : "bg-background text-muted-foreground ring-border/20 hover:text-foreground",
      )}
    >
      {label}
    </button>
  );
}

function NewsThumb({ item }: { item: NewsItem }) {
  if (item.image_url) {
    return <img src={item.image_url} alt="" className="h-full w-full object-cover" />;
  }
  return (
    <span className="flex h-full min-h-32 w-full items-center justify-center bg-brand/10 text-brand">
      <Bell className="size-5" aria-hidden="true" />
    </span>
  );
}

function NewsDetail({
  items,
  selectedNewsId,
  onSelectedNewsChange,
  onClose,
}: {
  items: NewsItem[];
  selectedNewsId: string;
  onSelectedNewsChange: (newsId: string) => void;
  onClose: () => void;
}) {
  const activeIndex = Math.max(
    0,
    items.findIndex((item) => item.id === selectedNewsId),
  );
  const item = items[activeIndex];

  if (!item) return null;

  function moveStory(direction: -1 | 1) {
    const nextItem = items[activeIndex + direction];
    if (!nextItem) return;
    onSelectedNewsChange(nextItem.id);
  }

  return (
    <div className="fixed inset-0 z-50 bg-background/80 px-4 py-6 backdrop-blur-sm">
      <div
        role="dialog"
        aria-modal="true"
        className="mx-auto max-h-[calc(100vh-3rem)] max-w-2xl overflow-y-auto rounded-xl bg-background ring-1 ring-border/35 dark:ring-white/10"
      >
        <div className="flex items-center justify-between gap-3 border-b border-border/30 p-4 dark:border-white/8">
          <div className="min-w-0">
            <p className="text-xs font-black uppercase tracking-[0.14em] text-brand">
              {item.source_name}
            </p>
            <p className="mt-0.5 text-xs font-semibold text-muted-foreground">
              Story {activeIndex + 1} of {items.length}
            </p>
          </div>
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={onClose}
            className="size-8 px-0"
            aria-label="Close news"
          >
            <X className="size-4" aria-hidden="true" />
          </Button>
        </div>
        <div className="p-4">
          {item.image_url ? (
            <PreviewableImage
              preview={{
                src: item.image_url,
                alt: item.title,
                kind: "news",
                title: item.title,
                description: "News image linked to this civic update.",
              }}
              className="mb-4 rounded-lg"
            >
              <img
                src={item.image_url}
                alt=""
                className="aspect-video w-full rounded-lg object-cover"
              />
            </PreviewableImage>
          ) : null}
          <h2 className="font-serif text-2xl font-semibold leading-8">{item.title}</h2>
          <p className="mt-3 max-h-56 overflow-y-auto pr-1 text-sm leading-7 text-muted-foreground [scrollbar-width:thin]">
            {cleanText(item.detailed_summary || item.classification_summary || item.summary)}
          </p>
          <div className="mt-5 flex items-center justify-between gap-3 border-t border-border/30 pt-4 dark:border-white/8">
            <span className="text-xs font-semibold capitalize text-muted-foreground">
              {[item.geography_level, item.detected_district, item.detected_state]
                .filter(Boolean)
                .join(" · ")}
            </span>
            <div className="flex shrink-0 items-center gap-2">
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => moveStory(-1)}
                disabled={activeIndex === 0}
                className="size-8 px-0"
                aria-label="Previous story"
              >
                <ChevronLeft className="size-4" aria-hidden="true" />
              </Button>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => moveStory(1)}
                disabled={activeIndex >= items.length - 1}
                className="size-8 px-0"
                aria-label="Next story"
              >
                <ChevronRight className="size-4" aria-hidden="true" />
              </Button>
              <a
                href={item.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-8 items-center gap-1 rounded-md bg-brand px-3 text-xs font-black text-primary-foreground"
              >
                Read source
                <ExternalLink className="size-3.5" aria-hidden="true" />
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function cleanText(value: string) {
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
