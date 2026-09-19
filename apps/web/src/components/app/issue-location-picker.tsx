"use client";

import { Icon } from "@iconify/react";
import {
  AttributionControl,
  Map,
  type Map as MapLibreMap,
  Marker,
  NavigationControl,
  type MapMouseEvent,
} from "maplibre-gl";
import { useEffect, useRef } from "react";

import { ensureMapLibreWorkerUrl } from "@/lib/maplibre-worker";
import { cn } from "@/lib/utils";

export type IssueCoordinates = {
  latitude: number;
  longitude: number;
};

export function IssueLocationPicker({
  value,
  onChange,
  className,
  mapClassName,
}: {
  value: IssueCoordinates | null;
  onChange: (coordinates: IssueCoordinates | null) => void;
  className?: string;
  mapClassName?: string;
}) {
  const mapRef = useRef<MapLibreMap | null>(null);
  const markerRef = useRef<Marker | null>(null);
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
        layers: [{ id: "osm", type: "raster", source: "osm" }],
      },
      center: [82.8, 22.8],
      zoom: 3.7,
      minZoom: 3,
      maxZoom: 16,
      cooperativeGestures: true,
      attributionControl: false,
    });

    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new AttributionControl({ compact: true }), "bottom-right");
    map.on("click", (event: MapMouseEvent) => {
      onChange({
        latitude: event.lngLat.lat,
        longitude: event.lngLat.lng,
      });
    });

    mapRef.current = map;
    window.requestAnimationFrame(() => map.resize());

    return () => {
      markerRef.current?.remove();
      markerRef.current = null;
      map.remove();
      mapRef.current = null;
    };
  }, [onChange]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markerRef.current?.remove();
    markerRef.current = null;

    if (!value) return;

    const markerElement = document.createElement("div");
    markerElement.className = "crox-request-map-marker";

    markerRef.current = new Marker({ element: markerElement, anchor: "center" })
      .setLngLat([value.longitude, value.latitude])
      .addTo(map);
  }, [value]);

  return (
    <div className={cn("space-y-2", className)}>
      <div
        ref={containerRef}
        className={cn(
          "h-[18rem] overflow-hidden rounded-2xl bg-background ring-1 ring-border/30 dark:ring-white/8",
          mapClassName,
        )}
        aria-label="Choose issue coordinates"
      />
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-semibold text-muted-foreground">
          {value
            ? `${value.latitude.toFixed(5)}, ${value.longitude.toFixed(5)}`
            : "Click the map to place the issue pin."}
        </span>
        {value ? (
          <button
            type="button"
            onClick={() => onChange(null)}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-1 font-bold text-brand transition hover:bg-brand/10"
          >
            <Icon icon="material-symbols:close-rounded" className="size-3.5" aria-hidden="true" />
            Clear pin
          </button>
        ) : null}
      </div>
    </div>
  );
}
