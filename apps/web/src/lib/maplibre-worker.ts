import { getWorkerUrl, setWorkerUrl } from "maplibre-gl";

const MAPLIBRE_WORKER_URL = "/workers/maplibre-gl-worker.mjs";

export function ensureMapLibreWorkerUrl() {
  if (getWorkerUrl() !== MAPLIBRE_WORKER_URL) {
    setWorkerUrl(MAPLIBRE_WORKER_URL);
  }
}
