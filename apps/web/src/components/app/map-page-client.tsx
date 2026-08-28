"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useEffect, useMemo, useState } from "react";

import { IndiaIssueMap } from "@/components/app/india-issue-map";
import { IssueCard } from "@/components/app/issue-card";
import { Button } from "@/components/ui/button";
import { issueRooms, mapRegions, type IssueRoom, type IssueStatus } from "@/lib/crox-data";
import { listIssues, type Issue } from "@/lib/crox-issues";

export function MapPageClient() {
  const { getToken } = useAuth();
  const [publishedIssues, setPublishedIssues] = useState<Issue[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function loadIssues() {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      setPublishedIssues(await listIssues(getToken));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Could not load issue map.",
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void loadIssues();
    }, 0);

    return () => window.clearTimeout(timeoutId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const visibleIssues = useMemo(() => {
    const dynamicRooms = publishedIssues
      .filter((issue) => issue.latitude !== null && issue.longitude !== null)
      .map(issueToRoom);
    const dynamicSlugs = new Set(dynamicRooms.map((issue) => issue.slug));

    return [
      ...dynamicRooms,
      ...issueRooms.filter((issue) => !dynamicSlugs.has(issue.slug)),
    ];
  }, [publishedIssues]);

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Map</p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">Watch issues by geography.</h1>
          </div>
          <div className="flex items-center gap-2">
            <Button size="sm" variant="ghost" aria-label="Search map">
              <Icon icon="material-symbols:search-rounded" className="size-4" aria-hidden="true" />
            </Button>
            <Button size="sm" variant="ghost" aria-label="Filter map">
              <Icon icon="material-symbols:filter-list-rounded" className="size-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
      </header>

      <div className="space-y-5 px-4 py-5 pb-24">
        {errorMessage ? (
          <div className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
              <Button type="button" size="sm" variant="secondary" onClick={() => void loadIssues()}>
                Retry
              </Button>
            </div>
          </div>
        ) : null}

        <IndiaIssueMap large issues={visibleIssues} />

        <section className="rounded-3xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="mb-4 flex items-center gap-2">
            <Icon icon="material-symbols:map-rounded" className="size-4 text-brand" aria-hidden="true" />
            <h2 className="text-sm font-bold">Regional signal</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {mapRegions.map((region) => (
              <div key={region.name} className="rounded-2xl bg-background/64 p-4 ring-1 ring-border/20 dark:ring-white/8">
                <p className="text-sm font-bold">{region.name}</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  {region.scope} · {region.issueCount} issue rooms
                </p>
                <p className="mt-3 text-xs font-bold text-brand">{region.status}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="overflow-hidden rounded-3xl bg-background ring-1 ring-border/25 dark:ring-white/8">
          <div className="flex items-center justify-between gap-3 border-b border-border/25 px-4 py-4 dark:border-white/8">
            <h2 className="text-sm font-bold">Issue rooms on map</h2>
            {isLoading ? (
              <span className="text-xs font-semibold text-muted-foreground">Loading live rooms</span>
            ) : null}
          </div>
          {visibleIssues.map((issue) => (
            <IssueCard key={issue.slug} issue={issue} compact />
          ))}
        </section>
      </div>
    </>
  );
}

function issueToRoom(issue: Issue): IssueRoom {
  const status = mapIssueStatus(issue.status);

  return {
    slug: issue.slug,
    title: issue.title,
    topic: toTitleCase(issue.topic),
    status,
    scope: issue.scope,
    location: issue.location,
    coordinates:
      issue.latitude !== null && issue.longitude !== null
        ? `${issue.latitude.toFixed(5)}, ${issue.longitude.toFixed(5)}`
        : "Location pending",
    lngLat: [issue.longitude ?? 82.8, issue.latitude ?? 22.8],
    summary: issue.description,
    createdBy: "Crox user",
    createdByHandle: "profile",
    creatorRole: "Issue requester",
    createdAt: formatDate(issue.created_at),
    evidence: issue.evidence_note ? 1 : 0,
    discussion: 0,
    affected: "New",
    supporters: "0",
    needs: ["Evidence review", "Local verification", "Moderator updates"],
    accountable: [],
    progress: ["Issue approved", "Room opened", "Evidence review started"],
    experts: [],
    evidenceItems: issue.evidence_note
      ? [
          {
            label: "Initial evidence note",
            detail: issue.evidence_note,
            status: "Under review",
          },
        ]
      : [],
  };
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
