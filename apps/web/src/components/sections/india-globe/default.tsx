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

const issueDetails: Partial<Record<string, IssueMarker>> = {
  "India-wide": {
    status: "urgent",
    title: "Exam paper leak escalation",
    location: "National",
    evidence: "18 reports",
    affected: "India-wide",
    color: "#22c55e",
  },
  "Andhra Pradesh": {
    status: "review",
    title: "Coastal drainage damage",
    location: "Vijayawada",
    evidence: "4 photos",
    affected: "86 affected",
    color: "#14b8a6",
  },
  "Arunachal Pradesh": {
    status: "action",
    title: "Border road connectivity gap",
    location: "Lower Subansiri",
    evidence: "3 files",
    affected: "42 affected",
    color: "#38bdf8",
  },
  Assam: {
    status: "live",
    title: "Urban waterlogging room",
    location: "Guwahati",
    evidence: "6 photos",
    affected: "124 affected",
    color: "#14b8a6",
  },
  Bihar: {
    status: "review",
    title: "Hospital medicine shortage",
    location: "Patna",
    evidence: "3 sources",
    affected: "71 affected",
    color: "#f59e0b",
  },
  Chhattisgarh: {
    status: "action",
    title: "Forest road access blocked",
    location: "Bastar",
    evidence: "5 photos",
    affected: "58 affected",
    color: "#84cc16",
  },
  Goa: {
    status: "review",
    title: "Beach waste pickup delay",
    location: "North Goa",
    evidence: "4 photos",
    affected: "39 affected",
    color: "#06b6d4",
  },
  Gujarat: {
    status: "action",
    title: "Industrial air complaints",
    location: "Ankleshwar",
    evidence: "7 reports",
    affected: "116 affected",
    color: "#f97316",
  },
  Haryana: {
    status: "review",
    title: "School transport safety",
    location: "Gurugram",
    evidence: "3 photos",
    affected: "51 affected",
    color: "#a78bfa",
  },
  "Himachal Pradesh": {
    status: "urgent",
    title: "Landslide road closure",
    location: "Mandi",
    evidence: "5 photos",
    affected: "92 affected",
    color: "#fb7185",
  },
  Jharkhand: {
    status: "review",
    title: "Mining dust exposure",
    location: "Dhanbad",
    evidence: "4 files",
    affected: "68 affected",
    color: "#f59e0b",
  },
  Karnataka: {
    status: "live",
    title: "Lake encroachment watch",
    location: "Bengaluru",
    evidence: "9 records",
    affected: "143 affected",
    color: "#14b8a6",
  },
  Kerala: {
    status: "action",
    title: "Coastal erosion repairs",
    location: "Alappuzha",
    evidence: "6 photos",
    affected: "88 affected",
    color: "#06b6d4",
  },
  "Madhya Pradesh": {
    status: "review",
    title: "Irrigation canal repair",
    location: "Sehore",
    evidence: "3 photos",
    affected: "64 affected",
    color: "#84cc16",
  },
  Maharashtra: {
    status: "action",
    title: "Railway bridge repair",
    location: "Mumbai",
    evidence: "8 files",
    affected: "201 affected",
    color: "#f97316",
  },
  Manipur: {
    status: "urgent",
    title: "Relief camp supplies",
    location: "Imphal",
    evidence: "4 reports",
    affected: "97 affected",
    color: "#fb7185",
  },
  Meghalaya: {
    status: "review",
    title: "Hill road sinking",
    location: "Shillong",
    evidence: "3 photos",
    affected: "47 affected",
    color: "#38bdf8",
  },
  Mizoram: {
    status: "action",
    title: "Power outage cluster",
    location: "Aizawl",
    evidence: "5 reports",
    affected: "73 affected",
    color: "#a78bfa",
  },
  Nagaland: {
    status: "review",
    title: "Health centre staffing gap",
    location: "Kohima",
    evidence: "3 files",
    affected: "44 affected",
    color: "#f59e0b",
  },
  Odisha: {
    status: "action",
    title: "Cyclone shelter repair",
    location: "Puri",
    evidence: "5 photos",
    affected: "118 affected",
    color: "#06b6d4",
  },
  Punjab: {
    status: "review",
    title: "Crop smoke complaints",
    location: "Ludhiana",
    evidence: "4 reports",
    affected: "77 affected",
    color: "#f97316",
  },
  Rajasthan: {
    status: "urgent",
    title: "Drinking water tanker delay",
    location: "Barmer",
    evidence: "6 photos",
    affected: "132 affected",
    color: "#fb7185",
  },
  Sikkim: {
    status: "urgent",
    title: "Glacial flood warning",
    location: "Mangan",
    evidence: "4 files",
    affected: "61 affected",
    color: "#38bdf8",
  },
  "Tamil Nadu": {
    status: "review",
    title: "Bus depot sanitation",
    location: "Chennai",
    evidence: "3 photos",
    affected: "55 affected",
    color: "#14b8a6",
  },
  Telangana: {
    status: "action",
    title: "Hostel food safety",
    location: "Hyderabad",
    evidence: "5 reports",
    affected: "81 affected",
    color: "#a78bfa",
  },
  Tripura: {
    status: "review",
    title: "Flood relief audit",
    location: "Agartala",
    evidence: "4 files",
    affected: "49 affected",
    color: "#06b6d4",
  },
  "Uttar Pradesh": {
    status: "live",
    title: "Exam centre complaints",
    location: "Lucknow",
    evidence: "11 reports",
    affected: "238 affected",
    color: "#22c55e",
  },
  Uttarakhand: {
    status: "urgent",
    title: "Pilgrim route landslide",
    location: "Rudraprayag",
    evidence: "7 photos",
    affected: "104 affected",
    color: "#fb7185",
  },
  "West Bengal": {
    status: "action",
    title: "Drainage pump failure",
    location: "Kolkata",
    evidence: "5 photos",
    affected: "99 affected",
    color: "#14b8a6",
  },
  Delhi: {
    status: "live",
    title: "Air quality school safety",
    location: "Delhi NCR",
    evidence: "10 records",
    affected: "310 affected",
    color: "#22c55e",
  },
  "Jammu & Kashmir": {
    status: "review",
    title: "Snow clearance delay",
    location: "Anantnag",
    evidence: "3 photos",
    affected: "46 affected",
    color: "#38bdf8",
  },
  Ladakh: {
    status: "action",
    title: "Winter medical evacuation",
    location: "Leh",
    evidence: "4 reports",
    affected: "29 affected",
    color: "#a78bfa",
  },
  Chandigarh: {
    status: "review",
    title: "Streetlight outage cluster",
    location: "Sector 22",
    evidence: "3 photos",
    affected: "38 affected",
    color: "#f59e0b",
  },
  Puducherry: {
    status: "action",
    title: "Coastal road erosion",
    location: "Puducherry",
    evidence: "4 photos",
    affected: "43 affected",
    color: "#06b6d4",
  },
  "Andaman & Nicobar": {
    status: "review",
    title: "Ferry safety disruption",
    location: "Port Blair",
    evidence: "3 reports",
    affected: "57 affected",
    color: "#38bdf8",
  },
  Lakshadweep: {
    status: "action",
    title: "Island waste handling",
    location: "Kavaratti",
    evidence: "3 photos",
    affected: "33 affected",
    color: "#14b8a6",
  },
  "Dadra & Nagar Haveli": {
    status: "review",
    title: "Factory discharge complaint",
    location: "Silvassa",
    evidence: "4 files",
    affected: "62 affected",
    color: "#f97316",
  },
  "Daman & Diu": {
    status: "action",
    title: "Harbour waste dumping",
    location: "Diu",
    evidence: "3 photos",
    affected: "36 affected",
    color: "#06b6d4",
  },
};

const indiaMarkerCoordinates: Array<Omit<StateMarker, "issue" | "nationalEvidence">> = [
  { name: "India-wide", kind: "national", lat: 22.97, lng: 78.66 },
  { name: "Andhra Pradesh", kind: "state", lat: 15.91, lng: 79.74 },
  { name: "Arunachal Pradesh", kind: "state", lat: 28.22, lng: 94.73 },
  { name: "Assam", kind: "state", lat: 26.2, lng: 92.94 },
  { name: "Bihar", kind: "state", lat: 25.1, lng: 85.31 },
  { name: "Chhattisgarh", kind: "state", lat: 21.28, lng: 81.86 },
  { name: "Goa", kind: "state", lat: 15.3, lng: 74.12 },
  { name: "Gujarat", kind: "state", lat: 22.26, lng: 71.19 },
  { name: "Haryana", kind: "state", lat: 29.06, lng: 76.09 },
  { name: "Himachal Pradesh", kind: "state", lat: 31.1, lng: 77.17 },
  { name: "Jharkhand", kind: "state", lat: 23.61, lng: 85.28 },
  { name: "Karnataka", kind: "state", lat: 15.32, lng: 75.71 },
  { name: "Kerala", kind: "state", lat: 10.85, lng: 76.27 },
  { name: "Madhya Pradesh", kind: "state", lat: 22.97, lng: 78.66 },
  { name: "Maharashtra", kind: "state", lat: 19.75, lng: 75.71 },
  { name: "Manipur", kind: "state", lat: 24.66, lng: 93.9 },
  { name: "Meghalaya", kind: "state", lat: 25.47, lng: 91.37 },
  { name: "Mizoram", kind: "state", lat: 23.16, lng: 92.94 },
  { name: "Nagaland", kind: "state", lat: 26.16, lng: 94.56 },
  { name: "Odisha", kind: "state", lat: 20.95, lng: 85.1 },
  { name: "Punjab", kind: "state", lat: 31.15, lng: 75.34 },
  { name: "Rajasthan", kind: "state", lat: 27.02, lng: 74.22 },
  { name: "Sikkim", kind: "state", lat: 27.53, lng: 88.51 },
  { name: "Tamil Nadu", kind: "state", lat: 11.13, lng: 78.65 },
  { name: "Telangana", kind: "state", lat: 18.11, lng: 79.02 },
  { name: "Tripura", kind: "state", lat: 23.94, lng: 91.99 },
  { name: "Uttar Pradesh", kind: "state", lat: 26.85, lng: 80.95 },
  { name: "Uttarakhand", kind: "state", lat: 30.07, lng: 79.02 },
  { name: "West Bengal", kind: "state", lat: 22.99, lng: 87.85 },
  { name: "Delhi", kind: "ut", lat: 28.61, lng: 77.21 },
  { name: "Jammu & Kashmir", kind: "ut", lat: 33.78, lng: 76.58 },
  { name: "Ladakh", kind: "ut", lat: 34.23, lng: 77.56 },
  { name: "Chandigarh", kind: "ut", lat: 30.73, lng: 76.78 },
  { name: "Puducherry", kind: "ut", lat: 11.94, lng: 79.81 },
  { name: "Andaman & Nicobar", kind: "ut", lat: 11.74, lng: 92.66 },
  { name: "Lakshadweep", kind: "ut", lat: 10.57, lng: 72.64 },
  { name: "Dadra & Nagar Haveli", kind: "ut", lat: 20.22, lng: 73.02 },
  { name: "Daman & Diu", kind: "ut", lat: 20.42, lng: 72.85 },
];

const indiaMarkers: StateMarker[] = indiaMarkerCoordinates.map((marker) => ({
  ...marker,
  issue: issueDetails[marker.name],
}));

const issueCards = indiaMarkers.filter((marker) => marker.issue);
const pulsingIssueCards = issueCards.filter(
  (marker, index) => marker.kind === "national" || index % 4 === 0,
);
const nationalEvidenceStateNames = new Set<string>();
const signalArcs: SignalArc[] = [];

const INDIA_GLOBE_VIEW = { lat: 22.6, lng: 79.2 };

function deterministicUnit(index: number) {
  const value = Math.sin(index * 12.9898) * 43758.5453;
  return value - Math.floor(value);
}

export function IndiaGlobe() {
  const globeRef = useRef<GlobeMethods | undefined>(undefined);
  const [hovered, setHovered] = useState<StateMarker | null>(null);
  const [globeWidth, setGlobeWidth] = useState(760);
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
          const value = 120 + Math.round(deterministicUnit(index) * 90);
          context.fillStyle = `rgb(${value} ${value} ${value})`;
          context.fillRect(
            deterministicUnit(index + 1000) * canvas.width,
            deterministicUnit(index + 2000) * canvas.height,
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
    const updateWidth = () => {
      const viewportWidth = window.innerWidth;
      const compact = viewportWidth < 640;
      const scale = compact ? 1.08 : 0.52;
      const minWidth = compact ? 340 : 680;
      const maxWidth = compact ? 470 : 860;

      setGlobeWidth(Math.min(Math.max(viewportWidth * scale, minWidth), maxWidth));
    };

    const firstFrame = window.requestAnimationFrame(updateWidth);
    const secondFrame = window.requestAnimationFrame(() => {
      window.requestAnimationFrame(updateWidth);
    });

    window.addEventListener("resize", updateWidth);

    return () => {
      window.cancelAnimationFrame(firstFrame);
      window.cancelAnimationFrame(secondFrame);
      window.removeEventListener("resize", updateWidth);
    };
  }, []);

  const handleGlobeReady = useCallback(() => {
    const globe = globeRef.current;

    if (!globe) {
      return;
    }

    globe.pointOfView(
      {
        ...INDIA_GLOBE_VIEW,
        altitude: globeWidth < 500 ? 1.72 : 1.42,
      },
      900,
    );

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
      {
        ...INDIA_GLOBE_VIEW,
        altitude: globeWidth < 500 ? 1.72 : 1.42,
      },
      450,
    );
  }, [globeWidth, stateFeatures.length]);

  const isCompact = globeWidth < 500;
  const globeHeight = isCompact ? 330 : 620;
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
    <div className="animate-appear pointer-events-auto relative -mb-10 mt-0 h-[360px] w-full max-w-none opacity-0 delay-500 sm:-mb-24 sm:-mt-4 sm:h-[640px] sm:w-screen md:-mt-6 md:h-[700px]">
      <div
        className="pointer-events-none absolute left-1/2 top-8 h-64 w-[min(84vw,840px)] -translate-x-1/2 rounded-full opacity-45 blur-3xl [mask-image:radial-gradient(ellipse_at_center,black_0%,black_38%,transparent_70%)] sm:top-10 sm:h-80 md:h-96"
        style={{
          background:
            "radial-gradient(ellipse at center, color-mix(in oklch, var(--foreground) 9%, transparent) 0%, color-mix(in oklch, var(--brand) 6%, transparent) 38%, transparent 72%)",
        }}
      />
      <div className="absolute left-1/2 top-16 h-36 w-56 -translate-x-1/2 rounded-full bg-white/6 blur-3xl sm:top-24 sm:h-48 sm:w-72" />
      <div className="absolute inset-x-0 bottom-0 z-10 h-24 bg-linear-to-b from-transparent to-background sm:h-40" />
      <div className="relative mx-auto flex h-full w-full items-center justify-center overflow-visible sm:w-screen">
        <Globe
          ref={globeRef}
          width={globeWidth}
          height={globeHeight}
          globeOffset={[isCompact ? 10 : 18, isCompact ? 38 : 56]}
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
          ringsData={pulsingIssueCards}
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
