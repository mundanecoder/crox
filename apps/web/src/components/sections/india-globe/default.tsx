"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Icon } from "@iconify/react";
import { CanvasTexture, Color, MeshPhongMaterial } from "three";
import type { GlobeMethods } from "react-globe.gl";

const Globe = dynamic(() => import("react-globe.gl"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[420px] items-center justify-center text-sm font-medium text-muted-foreground">
      Loading India issue map
    </div>
  ),
});

type StateMarker = {
  name: string;
  kind: "state" | "ut" | "national";
  lat: number;
  lng: number;
  issue?: IssueMarker;
  nationalEvidence?: boolean;
};

type IssueMarker = {
  status: "urgent" | "review" | "action" | "live";
  title: string;
  location: string;
  evidence: string;
  affected: string;
  color: string;
};

type IndiaStateFeature = {
  type: "Feature";
  properties: {
    STNAME?: string;
    STNAME_SH?: string;
  };
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: unknown;
  };
};

type BoundaryPath = {
  state: string;
  issue?: IssueMarker;
  nationalEvidence?: boolean;
  points: Array<{
    lat: number;
    lng: number;
  }>;
};

type SignalArc = {
  startLat: number;
  startLng: number;
  endLat: number;
  endLng: number;
  color: string;
  title: string;
};

const issueDetails: Record<string, IssueMarker> = {
  "India-wide": {
    status: "urgent",
    title: "NEET paper leak accountability room",
    location: "India-wide issue room",
    evidence: "128 reports",
    affected: "Students nationwide",
    color: "#f97316",
  },
  Assam: {
    status: "urgent",
    title: "Flood response room",
    location: "Barpeta, Assam",
    evidence: "86 evidence",
    affected: "2.4k affected",
    color: "#ef4444",
  },
  Bihar: {
    status: "review",
    title: "PHC night staff review",
    location: "District health room",
    evidence: "19 evidence",
    affected: "14k affected",
    color: "#f59e0b",
  },
  Delhi: {
    status: "live",
    title: "Open drain action room",
    location: "Locality / Delhi",
    evidence: "51 evidence",
    affected: "1.1k affected",
    color: "#38bdf8",
  },
  Karnataka: {
    status: "action",
    title: "Water contamination room",
    location: "Ward / Bengaluru",
    evidence: "34 evidence",
    affected: "890 affected",
    color: "#22c55e",
  },
  "Daman & Diu": {
    status: "review",
    title: "Coastal waste review room",
    location: "Daman & Diu",
    evidence: "22 evidence",
    affected: "310 affected",
    color: "#fb7185",
  },
  "Dadra & Nagar Haveli": {
    status: "action",
    title: "Industrial drainage action room",
    location: "Silvassa belt",
    evidence: "31 evidence",
    affected: "740 affected",
    color: "#a78bfa",
  },
  "Jammu & Kashmir": {
    status: "live",
    title: "Winter road access room",
    location: "District access route",
    evidence: "47 evidence",
    affected: "6.8k affected",
    color: "#60a5fa",
  },
  Maharashtra: {
    status: "urgent",
    title: "Urban flooding response room",
    location: "Mumbai metropolitan",
    evidence: "69 evidence",
    affected: "8.2k affected",
    color: "#f97316",
  },
  Odisha: {
    status: "review",
    title: "School sanitation review room",
    location: "Village / Odisha",
    evidence: "27 evidence",
    affected: "460 affected",
    color: "#eab308",
  },
  Rajasthan: {
    status: "action",
    title: "Water tanker delivery room",
    location: "Rural Rajasthan",
    evidence: "38 evidence",
    affected: "3.1k affected",
    color: "#14b8a6",
  },
  "Tamil Nadu": {
    status: "live",
    title: "Public hospital queue room",
    location: "District hospital",
    evidence: "44 evidence",
    affected: "1.7k affected",
    color: "#c084fc",
  },
  "Uttar Pradesh": {
    status: "review",
    title: "Public funds delay room",
    location: "District benefit office",
    evidence: "53 evidence",
    affected: "12k affected",
    color: "#facc15",
  },
};

const indiaMarkers: StateMarker[] = [
  {
    name: "India-wide",
    kind: "national",
    lat: 22.97,
    lng: 78.66,
    issue: issueDetails["India-wide"],
  },
  { name: "Andhra Pradesh", kind: "state", lat: 15.91, lng: 79.74 },
  { name: "Arunachal Pradesh", kind: "state", lat: 28.22, lng: 94.73 },
  { name: "Assam", kind: "state", lat: 26.2, lng: 92.94, issue: issueDetails.Assam },
  { name: "Bihar", kind: "state", lat: 25.1, lng: 85.31, issue: issueDetails.Bihar, nationalEvidence: true },
  { name: "Chhattisgarh", kind: "state", lat: 21.28, lng: 81.86 },
  { name: "Goa", kind: "state", lat: 15.3, lng: 74.12 },
  { name: "Gujarat", kind: "state", lat: 22.26, lng: 71.19, nationalEvidence: true },
  { name: "Haryana", kind: "state", lat: 29.06, lng: 76.09 },
  { name: "Himachal Pradesh", kind: "state", lat: 31.1, lng: 77.17 },
  { name: "Jharkhand", kind: "state", lat: 23.61, lng: 85.28 },
  { name: "Karnataka", kind: "state", lat: 15.32, lng: 75.71, issue: issueDetails.Karnataka },
  { name: "Kerala", kind: "state", lat: 10.85, lng: 76.27 },
  { name: "Madhya Pradesh", kind: "state", lat: 22.97, lng: 78.66 },
  { name: "Maharashtra", kind: "state", lat: 19.75, lng: 75.71, issue: issueDetails.Maharashtra, nationalEvidence: true },
  { name: "Manipur", kind: "state", lat: 24.66, lng: 93.9 },
  { name: "Meghalaya", kind: "state", lat: 25.47, lng: 91.37 },
  { name: "Mizoram", kind: "state", lat: 23.16, lng: 92.94 },
  { name: "Nagaland", kind: "state", lat: 26.16, lng: 94.56 },
  { name: "Odisha", kind: "state", lat: 20.95, lng: 85.1, issue: issueDetails.Odisha },
  { name: "Punjab", kind: "state", lat: 31.15, lng: 75.34 },
  { name: "Rajasthan", kind: "state", lat: 27.02, lng: 74.22, issue: issueDetails.Rajasthan, nationalEvidence: true },
  { name: "Sikkim", kind: "state", lat: 27.53, lng: 88.51 },
  { name: "Tamil Nadu", kind: "state", lat: 11.13, lng: 78.65, issue: issueDetails["Tamil Nadu"] },
  { name: "Telangana", kind: "state", lat: 18.11, lng: 79.02 },
  { name: "Tripura", kind: "state", lat: 23.94, lng: 91.99 },
  { name: "Uttar Pradesh", kind: "state", lat: 26.85, lng: 80.95, issue: issueDetails["Uttar Pradesh"], nationalEvidence: true },
  { name: "Uttarakhand", kind: "state", lat: 30.07, lng: 79.02 },
  { name: "West Bengal", kind: "state", lat: 22.99, lng: 87.85 },
  { name: "Delhi", kind: "ut", lat: 28.61, lng: 77.21, issue: issueDetails.Delhi, nationalEvidence: true },
  { name: "Jammu & Kashmir", kind: "ut", lat: 33.78, lng: 76.58, issue: issueDetails["Jammu & Kashmir"] },
  { name: "Ladakh", kind: "ut", lat: 34.23, lng: 77.56 },
  { name: "Chandigarh", kind: "ut", lat: 30.73, lng: 76.78 },
  { name: "Puducherry", kind: "ut", lat: 11.94, lng: 79.81 },
  { name: "Andaman & Nicobar", kind: "ut", lat: 11.74, lng: 92.66 },
  { name: "Lakshadweep", kind: "ut", lat: 10.57, lng: 72.64 },
  { name: "Dadra & Nagar Haveli", kind: "ut", lat: 20.22, lng: 73.02, issue: issueDetails["Dadra & Nagar Haveli"] },
  { name: "Daman & Diu", kind: "ut", lat: 20.42, lng: 72.85, issue: issueDetails["Daman & Diu"] },
];

const issueCards = indiaMarkers.filter((marker) => marker.issue);
const nationalIssueMarker = indiaMarkers.find((marker) => marker.kind === "national");
const nationalEvidenceStateNames = new Set(
  indiaMarkers
    .filter((marker) => marker.nationalEvidence)
    .map((marker) => marker.name),
);
const signalArcs: SignalArc[] = indiaMarkers
  .filter((marker) => marker.nationalEvidence)
  .map((marker) => ({
    startLat: nationalIssueMarker?.lat ?? 22.97,
    startLng: nationalIssueMarker?.lng ?? 78.66,
    endLat: marker.lat,
    endLng: marker.lng,
    color: issueDetails["India-wide"].color,
    title: `${marker.name} evidence signal`,
  }));

function seededUnit(index: number) {
  const value = Math.sin(index * 12.9898) * 43758.5453;
  return value - Math.floor(value);
}

export function IndiaGlobe() {
  const globeRef = useRef<GlobeMethods | undefined>(undefined);
  const globeWrapRef = useRef<HTMLDivElement | null>(null);
  const [hovered, setHovered] = useState<StateMarker | null>(null);
  const [globeWidth, setGlobeWidth] = useState(620);
  const [stateFeatures, setStateFeatures] = useState<IndiaStateFeature[]>([]);

  const globeMaterial = useMemo(
    () => {
      if (typeof document === "undefined") {
        return new MeshPhongMaterial({
          color: new Color("#202122"),
          emissive: new Color("#040405"),
          shininess: 22,
          specular: new Color("#525252"),
          opacity: 0.94,
          transparent: true,
        });
      }

      const canvas = document.createElement("canvas");
      canvas.width = 1024;
      canvas.height = 512;

      const context = canvas.getContext("2d");

      if (context) {
        const gradient = context.createRadialGradient(512, 190, 40, 512, 256, 540);
        gradient.addColorStop(0, "#303131");
        gradient.addColorStop(0.48, "#171819");
        gradient.addColorStop(1, "#070708");
        context.fillStyle = gradient;
        context.fillRect(0, 0, canvas.width, canvas.height);

        context.globalAlpha = 0.12;
        context.strokeStyle = "#ffffff";
        context.lineWidth = 1;

        for (let y = 42; y < canvas.height; y += 42) {
          context.beginPath();
          context.moveTo(0, y);
          context.bezierCurveTo(240, y - 18, 760, y + 18, canvas.width, y);
          context.stroke();
        }

        context.globalAlpha = 0.075;

        for (let x = 44; x < canvas.width; x += 48) {
          context.beginPath();
          context.moveTo(x, 0);
          context.bezierCurveTo(x + 34, 140, x - 34, 360, x, canvas.height);
          context.stroke();
        }

        context.globalAlpha = 0.035;

        for (let index = 0; index < 2200; index += 1) {
          const value = 120 + Math.round(seededUnit(index) * 90);
          context.fillStyle = `rgb(${value} ${value} ${value})`;
          context.fillRect(
            seededUnit(index + 1000) * canvas.width,
            seededUnit(index + 2000) * canvas.height,
            1,
            1,
          );
        }
      }

      const texture = new CanvasTexture(canvas);
      texture.needsUpdate = true;

      return new MeshPhongMaterial({
        color: new Color("#202122"),
        emissive: new Color("#040405"),
        map: texture,
        shininess: 22,
        specular: new Color("#525252"),
        opacity: 0.94,
        transparent: true,
      });
    },
    [],
  );

  useEffect(() => {
    let cancelled = false;

    fetch("/maps/india-states-lite.geojson")
      .then((response) => response.json())
      .then((geojson: { features?: IndiaStateFeature[] }) => {
        if (!cancelled) {
          setStateFeatures(geojson.features ?? []);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setStateFeatures([]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const node = globeWrapRef.current;

    if (!node) {
      return;
    }

    const updateWidth = () => {
      const compact = node.clientWidth < 640;
      const scale = compact ? 0.92 : 0.78;
      const minWidth = compact ? 300 : 340;
      const maxWidth = compact ? 430 : 720;

      setGlobeWidth(Math.min(Math.max(node.clientWidth * scale, minWidth), maxWidth));
    };

    updateWidth();

    const observer = new ResizeObserver(updateWidth);
    observer.observe(node);

    return () => observer.disconnect();
  }, []);

  const handleGlobeReady = useCallback(() => {
    const globe = globeRef.current;

    if (!globe) {
      return;
    }

    globe.pointOfView({ lat: 22, lng: 82, altitude: globeWidth < 500 ? 1.48 : 1.28 }, 900);

    const controls = globe.controls();
    controls.autoRotate = false;
    controls.autoRotateSpeed = 0.12;
    controls.enableZoom = false;
  }, [globeWidth]);

  useEffect(() => {
    if (!stateFeatures.length) {
      return;
    }

    globeRef.current?.pointOfView(
      { lat: 22, lng: 82, altitude: globeWidth < 500 ? 1.48 : 1.28 },
      450,
    );
  }, [globeWidth, stateFeatures.length]);

  const isCompact = globeWidth < 500;
  const globeHeight = isCompact ? 330 : 560;
  const getFeatureName = useCallback((feature: object) =>
    ((feature as IndiaStateFeature).properties.STNAME_SH ??
      (feature as IndiaStateFeature).properties.STNAME ??
      "")
      .toString()
      .trim(), []);
  const getFeatureIssue = useCallback(
    (feature: object) => issueDetails[getFeatureName(feature)],
    [getFeatureName],
  );
  const stateBoundaryPaths = useMemo<BoundaryPath[]>(() => {
    const toPath = (
      state: string,
      issue: IssueMarker | undefined,
      nationalEvidence: boolean,
      ring: unknown,
    ): BoundaryPath | null => {
      if (!Array.isArray(ring)) {
        return null;
      }

      const points = ring
        .map((coord) => {
          if (!Array.isArray(coord) || coord.length < 2) {
            return null;
          }

          const [lng, lat] = coord as [number, number];
          return { lat, lng };
        })
        .filter(Boolean) as BoundaryPath["points"];

      if (points.length < 3) {
        return null;
      }

      return { state, issue, nationalEvidence, points };
    };

    return stateFeatures.flatMap((feature) => {
      const state = getFeatureName(feature);
      const issue = getFeatureIssue(feature);
      const nationalEvidence = nationalEvidenceStateNames.has(state);
      const { type, coordinates } = feature.geometry;

      if (type === "Polygon" && Array.isArray(coordinates)) {
        const path = toPath(state, issue, nationalEvidence, coordinates[0]);
        return path ? [path] : [];
      }

      if (type === "MultiPolygon" && Array.isArray(coordinates)) {
        return coordinates.flatMap((polygon) => {
          if (!Array.isArray(polygon)) {
            return [];
          }

          const path = toPath(state, issue, nationalEvidence, polygon[0]);
          return path ? [path] : [];
        });
      }

      return [];
    });
  }, [getFeatureIssue, getFeatureName, stateFeatures]);

  return (
    <div className="animate-appear pointer-events-auto relative -mb-14 mt-0 h-[330px] w-full max-w-none opacity-0 delay-500 sm:-mb-28 sm:-mt-4 sm:h-[560px] sm:w-screen md:-mt-6 md:h-[640px]">
      <div
        className="pointer-events-none absolute left-1/2 top-8 h-64 w-[min(84vw,840px)] -translate-x-1/2 rounded-full opacity-45 blur-3xl [mask-image:radial-gradient(ellipse_at_center,black_0%,black_38%,transparent_70%)] sm:top-10 sm:h-80 md:h-96"
        style={{
          background:
            "radial-gradient(ellipse at center, color-mix(in oklch, var(--foreground) 9%, transparent) 0%, color-mix(in oklch, var(--brand) 6%, transparent) 38%, transparent 72%)",
        }}
      />
      <div className="pointer-events-none absolute left-1/2 top-20 h-px w-[min(70vw,680px)] -translate-x-1/2 bg-linear-to-r from-transparent via-brand/25 to-transparent sm:top-28" />
      <div className="absolute left-1/2 top-16 h-36 w-56 -translate-x-1/2 rounded-full bg-white/6 blur-3xl sm:top-24 sm:h-48 sm:w-72" />
      <div className="absolute inset-x-0 bottom-0 z-10 h-24 bg-linear-to-b from-transparent to-background sm:h-40" />
      <div
        ref={globeWrapRef}
        className="relative mx-auto flex h-full w-full items-center justify-center overflow-visible sm:w-screen"
      >
        <Globe
          ref={globeRef}
          width={globeWidth}
          height={globeHeight}
          globeOffset={[isCompact ? -6 : 0, isCompact ? -16 : 8]}
          backgroundColor="rgba(0,0,0,0)"
          globeMaterial={globeMaterial}
          onGlobeReady={handleGlobeReady}
          showAtmosphere
          atmosphereColor="#8b8f98"
          atmosphereAltitude={0.045}
          showGraticules
          arcsData={signalArcs}
          arcStartLat={(arc) => (arc as SignalArc).startLat}
          arcStartLng={(arc) => (arc as SignalArc).startLng}
          arcEndLat={(arc) => (arc as SignalArc).endLat}
          arcEndLng={(arc) => (arc as SignalArc).endLng}
          arcColor={(arc: object) => {
            const color = (arc as SignalArc).color;
            return [`${color}00`, `${color}85`, `${color}20`];
          }}
          arcAltitude={0.09}
          arcStroke={0.42}
          arcDashLength={0.38}
          arcDashGap={1.15}
          arcDashAnimateTime={2600}
          arcLabel={(arc) => (arc as SignalArc).title}
          pathsData={stateBoundaryPaths}
          pathPoints={(path) => (path as BoundaryPath).points}
          pathPointLat={(point) => (point as BoundaryPath["points"][number]).lat}
          pathPointLng={(point) => (point as BoundaryPath["points"][number]).lng}
          pathPointAlt={() => 0.026}
          pathColor={(path: object) => {
            const item = path as BoundaryPath;
            const issue = item.issue;
            return issue ? issue.color : "rgba(255, 255, 255, 0.54)";
          }}
          pathStroke={(path) => {
            const item = path as BoundaryPath;
            return item.issue ? 1.85 : item.nationalEvidence ? 0.9 : 0.62;
          }}
          pathLabel={(path) => {
            const item = path as BoundaryPath;
            return item.issue
              ? `<strong>${item.state}</strong><br/>${item.issue.title}<br/>${item.issue.evidence} · ${item.issue.affected}`
              : item.nationalEvidence
                ? `<strong>${item.state}</strong><br/>Evidence linked to NEET India-wide room`
              : item.state;
          }}
          onPathHover={(path) => {
            const item = path as BoundaryPath | null;
            const state = item?.state ?? "";
            setHovered(indiaMarkers.find((marker) => marker.name === state) ?? null);
          }}
          pointsData={issueCards}
          pointLat={(marker) => (marker as StateMarker).lat}
          pointLng={(marker) => (marker as StateMarker).lng}
          pointColor={(marker) => (marker as StateMarker).issue?.color ?? "#f8fafc"}
          pointRadius={(marker) => ((marker as StateMarker).kind === "national" ? 0.32 : 0.18)}
          pointAltitude={(marker) => ((marker as StateMarker).kind === "national" ? 0.09 : 0.06)}
          pointResolution={18}
          pointLabel={(marker) => {
            const item = marker as StateMarker;
            return item.issue
              ? `<strong>${item.issue.title}</strong><br/>${item.name}<br/>${item.issue.evidence} · ${item.issue.affected}`
              : item.name;
          }}
          onPointHover={(marker) => setHovered((marker as StateMarker | null) ?? null)}
          ringsData={issueCards}
          ringLat={(marker) => (marker as StateMarker).lat}
          ringLng={(marker) => (marker as StateMarker).lng}
          ringColor={(marker: object) => {
            const color = (marker as StateMarker).issue?.color ?? "#f97316";
            return () => color;
          }}
          ringMaxRadius={(marker) => ((marker as StateMarker).kind === "national" ? 2.8 : 2.05)}
          ringPropagationSpeed={0.82}
          ringRepeatPeriod={(marker) => ((marker as StateMarker).kind === "national" ? 1450 : 1800)}
        />

        {hovered?.issue ? (
          <div className="absolute left-[58%] top-[36%] z-20 hidden w-[286px] rounded-2xl bg-background/88 p-3.5 text-left shadow-2xl ring-1 ring-border/30 backdrop-blur-xl md:block dark:ring-white/10">
            <span className="absolute -left-10 top-9 h-px w-10 bg-linear-to-l from-border to-transparent" />
            <span
              className="absolute -left-11 top-[2.05rem] size-2 rounded-full"
              style={{ backgroundColor: hovered.issue.color }}
            />
            <div className="flex items-start gap-3">
              <span
                className="mt-1 flex size-9 shrink-0 items-center justify-center rounded-full"
                style={{
                  backgroundColor: `${hovered.issue.color}20`,
                  color: hovered.issue.color,
                }}
              >
                <Icon icon="material-symbols:location-on" className="size-4" aria-hidden="true" />
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-3">
                  <p className="truncate text-sm font-semibold text-foreground">
                    {hovered.issue.title}
                  </p>
                  <span className="rounded-full bg-muted/55 px-2 py-0.5 text-[10px] font-semibold capitalize text-muted-foreground">
                    {hovered.issue.status}
                  </span>
                </div>
                <p className="mt-1 text-xs font-medium text-muted-foreground">
                  {hovered.issue.location}
                </p>
                <div className="mt-3 flex flex-wrap gap-2 text-[11px] font-semibold text-foreground/90">
                  <span className="rounded-full bg-muted/45 px-2 py-1">
                    {hovered.issue.evidence}
                  </span>
                  <span className="rounded-full bg-muted/45 px-2 py-1">
                    {hovered.issue.affected}
                  </span>
                </div>
                <button
                  type="button"
                  className="mt-3 inline-flex h-8 items-center gap-1.5 rounded-full bg-primary px-3 text-[11px] font-semibold text-primary-foreground transition hover:brightness-110"
                >
                  Open room
                  <Icon icon="material-symbols:arrow-forward-rounded" className="size-3.5" aria-hidden="true" />
                </button>
              </div>
            </div>
          </div>
        ) : null}

      </div>
    </div>
  );
}
