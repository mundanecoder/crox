"use client";

import { Icon } from "@iconify/react";
import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  AttributionControl,
  LngLatBounds,
  type LngLatBoundsLike,
  Map,
  type Map as MapLibreMap,
  Marker,
  NavigationControl,
  Popup,
} from "maplibre-gl";

import { issueRooms } from "@/lib/crox-data";
import type { IssueRoom } from "@/lib/crox-data";
import { ensureMapLibreWorkerUrl } from "@/lib/maplibre-worker";

type IndiaIssueMapProps = {
  large?: boolean;
  focusSlug?: string;
  issues?: IssueRoom[];
};

export function IndiaIssueMap({
  large = false,
  focusSlug,
  issues = issueRooms,
}: IndiaIssueMapProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const focusedIssue = useMemo(
    () => issues.find((issue) => issue.slug === focusSlug),
    [focusSlug, issues],
  );
  const visibleIssues = useMemo(
    () => (focusedIssue ? [focusedIssue] : issues),
    [focusedIssue, issues],
  );

  useEffect(() => {
    if (!isExpanded) return;

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") setIsExpanded(false);
    }

    window.addEventListener("keydown", closeOnEscape);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [isExpanded]);

  return (
    <>
      <section className="relative overflow-hidden rounded-[1.6rem] bg-muted/20 p-4 ring-1 ring-border/25 dark:ring-white/8">
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              {focusedIssue ? "Issue location" : "Live issue map"}
            </p>
            <h2 className="mt-2 font-serif text-2xl font-semibold">
              {focusedIssue ? focusedIssue.location : "India-wide rooms, local proof."}
            </h2>
          </div>
          <button
            type="button"
            onClick={() => setIsExpanded(true)}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-bold text-brand transition hover:bg-brand/10"
          >
            <Icon icon="material-symbols:open-in-full-rounded" className="size-3.5" aria-hidden="true" />
            Expand map
          </button>
        </div>

        <div className="space-y-4">
          <IssueMapCanvas
            visibleIssues={visibleIssues}
            focusedIssue={focusedIssue}
            large={large}
            className={
              large
                ? "mx-auto h-[32rem] w-full max-w-[38rem] overflow-hidden rounded-3xl"
                : "mx-auto h-[22rem] w-full max-w-[32rem] overflow-hidden rounded-3xl"
            }
          />

          <IssueMapList
            visibleIssues={visibleIssues}
            limit={large ? 4 : 3}
            grid={large}
          />
        </div>
      </section>

      {isExpanded ? (
        <div
          className="fixed inset-0 z-[100] bg-background/96 p-3 backdrop-blur-xl sm:p-5"
          role="dialog"
          aria-modal="true"
          aria-label={focusedIssue ? `${focusedIssue.location} map` : "India-wide issue map"}
        >
          <div className="flex h-full flex-col overflow-hidden rounded-2xl border border-border/35 bg-background shadow-2xl dark:border-white/10">
            <header className="flex shrink-0 items-center justify-between gap-3 border-b border-border/35 px-4 py-3 dark:border-white/8">
              <div className="min-w-0">
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-brand">
                  {focusedIssue ? "Issue location" : "Live issue map"}
                </p>
                <h2 className="mt-1 truncate font-serif text-xl font-semibold sm:text-2xl">
                  {focusedIssue ? focusedIssue.location : "India-wide rooms, local proof."}
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setIsExpanded(false)}
                className="inline-flex size-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground transition hover:bg-muted/55 hover:text-foreground"
                aria-label="Close expanded map"
              >
                <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
              </button>
            </header>

            <div className="grid min-h-0 flex-1 gap-3 p-3 lg:grid-cols-[minmax(0,1fr)_21rem]">
              <IssueMapCanvas
                visibleIssues={visibleIssues}
                focusedIssue={focusedIssue}
                large
                className="h-[55dvh] min-h-[20rem] overflow-hidden rounded-xl lg:h-full lg:min-h-0"
              />
              <aside className="min-h-0 overflow-y-auto rounded-xl border border-border/25 bg-muted/18 p-3 dark:border-white/8">
                <div className="mb-3 flex items-center justify-between gap-3">
                  <h3 className="text-sm font-bold">
                    {focusedIssue ? "Selected issue" : "Issue rooms"}
                  </h3>
                  {!focusedIssue ? (
                    <Link href="/map" className="text-xs font-bold text-brand hover:underline">
                      Open map page
                    </Link>
                  ) : null}
                </div>
                <IssueMapList visibleIssues={visibleIssues} />
              </aside>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}

function IssueMapCanvas({
  visibleIssues,
  focusedIssue,
  large,
  className,
}: {
  visibleIssues: IssueRoom[];
  focusedIssue?: IssueRoom;
  large: boolean;
  className: string;
}) {
  const mapRef = useRef<MapLibreMap | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    ensureMapLibreWorkerUrl();

    const map = new Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: "raster",
            tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
            tileSize: 256,
            attribution: "OpenStreetMap",
          },
        },
        layers: [
          {
            id: "osm",
            type: "raster",
            source: "osm",
            paint: {
              "raster-saturation": -0.72,
              "raster-contrast": 0.18,
              "raster-brightness-min": 0.05,
              "raster-brightness-max": 0.72,
            },
          },
        ],
      },
      center: focusedIssue?.lngLat ?? [82.8, 22.8],
      zoom: focusedIssue ? 8.2 : 3.7,
      minZoom: 3,
      maxZoom: 15,
      cooperativeGestures: true,
      attributionControl: false,
    });

    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new AttributionControl({ compact: true }), "bottom-right");
    mapRef.current = map;
    window.requestAnimationFrame(() => map.resize());

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [focusedIssue]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const markers = visibleIssues.map((issue) => {
      const markerElement = document.createElement("a");
      markerElement.href = `/issues/${issue.slug}`;
      markerElement.className = "crox-map-marker";
      markerElement.style.setProperty("--marker-color", getIssueColor(issue));
      markerElement.setAttribute("aria-label", `Open ${issue.title}`);

      const popup = new Popup({
        closeButton: false,
        closeOnClick: false,
        offset: 18,
        className: "crox-map-popup",
      }).setHTML(getPopupHtml(issue));

      const marker = new Marker({ element: markerElement, anchor: "center" })
        .setLngLat(issue.lngLat)
        .setPopup(popup)
        .addTo(map);

      markerElement.addEventListener("mouseenter", () => popup.addTo(map));
      markerElement.addEventListener("mouseleave", () => popup.remove());

      return marker;
    });

    if (visibleIssues.length > 1) {
      const bounds = visibleIssues.reduce((nextBounds, issue) => {
        return nextBounds.extend(issue.lngLat);
      }, new LngLatBounds(visibleIssues[0].lngLat, visibleIssues[0].lngLat));

      map.fitBounds(bounds as LngLatBoundsLike, {
        padding: large ? 70 : 46,
        maxZoom: large ? 5.3 : 4.5,
        duration: 700,
      });
    } else if (visibleIssues[0]) {
      map.flyTo({
        center: visibleIssues[0].lngLat,
        zoom: large ? 9.2 : 8,
        duration: 700,
      });
    }

    return () => {
      markers.forEach((marker) => marker.remove());
    };
  }, [large, visibleIssues]);

  return <div ref={containerRef} className={className} />;
}

function IssueMapList({
  grid = false,
  visibleIssues,
  limit,
}: {
  grid?: boolean;
  visibleIssues: IssueRoom[];
  limit?: number;
}) {
  const issues = typeof limit === "number" ? visibleIssues.slice(0, limit) : visibleIssues;

  return (
    <div className={grid ? "grid gap-2 sm:grid-cols-2" : "space-y-2"}>
      {issues.length === 0 ? (
        <div className="rounded-xl bg-background/75 p-3 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          No approved issue rooms to show on the map yet.
        </div>
      ) : null}

      {issues.map((issue) => (
        <Link
          key={issue.slug}
          href={`/issues/${issue.slug}`}
          className="flex min-w-0 cursor-pointer items-center justify-between gap-3 rounded-xl bg-background/75 p-3 text-sm ring-1 ring-border/20 transition hover:bg-background dark:ring-white/8"
        >
          <span className="min-w-0">
            <span className="block truncate font-semibold">{issue.title}</span>
            <span className="mt-0.5 block text-xs text-muted-foreground">
              {issue.location} · {issue.evidence} evidence
            </span>
          </span>
          <span className="shrink-0 rounded-full bg-brand/10 px-2 py-1 text-[11px] font-bold text-brand">
            {issue.topic}
          </span>
        </Link>
      ))}
    </div>
  );
}

function getIssueColor(issue: IssueRoom) {
  if (issue.status === "Live hearing") return "oklch(72% 0.17 162)";
  if (issue.status === "Action planned") return "oklch(71.5% 0.143 215.221)";
  if (issue.status === "Moderator review") return "oklch(76% 0.16 84)";
  return "var(--brand)";
}

function getPopupHtml(issue: IssueRoom) {
  return `
    <div class="crox-map-popup-card">
      <div class="crox-map-popup-topic">${issue.topic} · ${issue.status}</div>
      <div class="crox-map-popup-title">${issue.title}</div>
      <div class="crox-map-popup-meta">${issue.location} · ${issue.evidence} evidence · ${issue.affected} affected</div>
    </div>
  `;
}
