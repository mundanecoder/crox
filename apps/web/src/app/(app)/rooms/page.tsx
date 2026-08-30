"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { IssueCard } from "@/components/app/issue-card";
import { RoomCardSkeleton } from "@/components/app/loading-skeletons";
import { Button } from "@/components/ui/button";
import { issueToRoom, listIssues, type Issue } from "@/lib/crox-issues";

const topicFilters = ["all", "water", "education", "health", "roads", "governance"];

export default function RoomsPage() {
  const { getToken } = useAuth();
  const [issues, setIssues] = useState<Issue[]>([]);
  const [topicFilter, setTopicFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function loadRooms() {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      setIssues(await listIssues(getToken));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Could not load issue rooms.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadRooms();
    }, 0);

    return () => window.clearTimeout(timeoutId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const visibleRooms = useMemo(() => {
    const query = search.trim().toLowerCase();
    return issues
      .filter((issue) => topicFilter === "all" || issue.topic === topicFilter)
      .filter((issue) => {
        if (!query) return true;
        return [issue.title, issue.description, issue.location, issue.topic]
          .join(" ")
          .toLowerCase()
          .includes(query);
      })
      .map(issueToRoom);
  }, [issues, search, topicFilter]);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Rooms
            </p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Approved issue rooms.
            </h1>
          </div>
          <Button size="sm" className="bg-brand text-primary-foreground hover:bg-brand/90" asChild>
            <Link href="/request-issue">
              <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
              Request issue
            </Link>
          </Button>
        </div>

        <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_11rem]">
          <label className="relative block">
            <span className="sr-only">Search rooms</span>
            <Icon
              icon="material-symbols:search-rounded"
              className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search rooms"
              className="h-10 w-full rounded-lg bg-background pl-9 pr-3 text-sm font-semibold outline-none ring-1 ring-border/30 focus:ring-brand"
            />
          </label>

          <label>
            <span className="sr-only">Topic filter</span>
            <select
              value={topicFilter}
              onChange={(event) => setTopicFilter(event.target.value)}
              className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
            >
              {topicFilters.map((topic) => (
                <option key={topic} value={topic}>
                  {topic === "all" ? "All topics" : topic}
                </option>
              ))}
            </select>
          </label>
        </div>
      </header>

      <section className="pb-24">
        {errorMessage ? (
          <div className="m-4 rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
              <Button type="button" size="sm" variant="secondary" onClick={() => void loadRooms()}>
                Retry
              </Button>
            </div>
          </div>
        ) : null}

        {isLoading ? (
          <div className="space-y-1">
            {Array.from({ length: 3 }).map((_, index) => (
              <RoomCardSkeleton key={index} />
            ))}
          </div>
        ) : null}

        {!isLoading && visibleRooms.length === 0 ? (
          <div className="m-4 rounded-xl bg-muted/18 p-5 ring-1 ring-border/20 dark:ring-white/8">
            <span className="flex size-9 items-center justify-center rounded-lg bg-brand/10 text-brand">
              <Icon icon="material-symbols:forum-rounded" className="size-4" aria-hidden="true" />
            </span>
            <h2 className="mt-3 text-sm font-semibold">No approved rooms found.</h2>
            <p className="mt-1 text-sm leading-6 text-muted-foreground">
              Approved issue requests will appear here as public rooms.
            </p>
          </div>
        ) : null}

        {visibleRooms.map((room) => (
          <IssueCard key={room.slug} issue={room} />
        ))}
      </section>
    </>
  );
}
