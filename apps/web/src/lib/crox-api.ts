type GetClerkToken = () => Promise<string | null>;

const API_ORIGIN =
  process.env.NEXT_PUBLIC_CROX_API_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://127.0.0.1:8000";
const PUBLIC_MEDIA_ORIGIN =
  process.env.NEXT_PUBLIC_CROX_PUBLIC_MEDIA_ORIGIN ??
  process.env.NEXT_PUBLIC_CROX_APP_URL ??
  API_ORIGIN;

export function croxApiUrl(path: string) {
  if (!API_ORIGIN) {
    throw new Error("NEXT_PUBLIC_CROX_API_URL is required outside development.");
  }

  return new URL(path, API_ORIGIN).toString();
}

export function croxPublicMediaUrl(path: string) {
  return new URL(
    `/api/v1/media/public/${path.replace(/^\/+/, "")}`,
    PUBLIC_MEDIA_ORIGIN,
  ).toString();
}

type CroxApiFetchOptions = Omit<RequestInit, "headers"> & {
  headers?: HeadersInit;
  getToken: GetClerkToken;
};

type CroxPublicApiFetchOptions = Omit<RequestInit, "headers"> & {
  headers?: HeadersInit;
};

export async function croxApiFetch(path: string, options: CroxApiFetchOptions) {
  const token = await options.getToken();
  const headers = new Headers(options.headers);

  if (!token) {
    throw new Error("Your sign-in session is not ready. Refresh and sign in again.");
  }

  headers.set("Authorization", `Bearer ${token}`);

  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  return fetch(croxApiUrl(path), {
    ...options,
    headers,
  });
}

export function croxPublicApiFetch(
  path: string,
  options: CroxPublicApiFetchOptions = {},
) {
  const headers = new Headers(options.headers);

  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  return fetch(croxApiUrl(path), {
    ...options,
    headers,
  });
}

export async function croxApiErrorMessage(
  response: Response,
  fallback = "Something went wrong. Try again.",
) {
  let detail: unknown;

  try {
    const body = await response.clone().json();
    detail = body?.detail;
  } catch {
    detail = null;
  }

  if (response.status === 401) {
    return "Your sign-in token could not be verified. Sign out, sign in again, and retry.";
  }

  if (response.status === 403) {
    if (
      typeof detail === "string" &&
      detail.trim() &&
      !detail.startsWith("Permission denied for ")
    ) {
      return detail;
    }
    return "You do not have permission to do this.";
  }

  if (response.status === 422) {
    return "Check the highlighted details and try again.";
  }

  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }

  return fallback;
}
