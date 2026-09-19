"use client";

import { Icon } from "@iconify/react";
import {
  AttributionControl,
  Map,
  type Map as MapLibreMap,
  Marker,
  NavigationControl,
} from "maplibre-gl";
import { useEffect, useRef } from "react";

import { ensureMapLibreWorkerUrl } from "@/lib/maplibre-worker";
import { cn } from "@/lib/utils";

export function IssuePinMap({
  latitude,
  longitude,
  label,
  className,
}: {
  latitude: number;
  longitude: number;
  label: string;
  className?: string;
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
      center: [longitude, latitude],
      zoom: 9.2,
      minZoom: 4,
      maxZoom: 15,
      cooperativeGestures: true,
      attributionControl: false,
    });

    const markerElement = document.createElement("div");
    markerElement.className = "crox-request-map-marker";
    markerElement.setAttribute("aria-label", label);

    markerRef.current = new Marker({ element: markerElement, anchor: "center" })
      .setLngLat([longitude, latitude])
      .addTo(map);

    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new AttributionControl({ compact: true }), "bottom-right");
    mapRef.current = map;
    window.requestAnimationFrame(() => map.resize());

    return () => {
      markerRef.current?.remove();
      markerRef.current = null;
      map.remove();
      mapRef.current = null;
    };
  }, [label, latitude, longitude]);

  return (
    <div className="space-y-2">
      <div
        ref={containerRef}
        className={cn(
          "h-52 overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/8",
          className,
        )}
        aria-label={label}
      />
      <p className="flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
        <Icon icon="material-symbols:my-location-rounded" className="size-3.5 text-brand" aria-hidden="true" />
        {latitude.toFixed(5)}, {longitude.toFixed(5)}
      </p>
    </div>
  );
}
