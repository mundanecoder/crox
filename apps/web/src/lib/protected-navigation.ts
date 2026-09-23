const protectedRoutePrefixes = [
  "/admin",
  "/creels",
  "/feed",
  "/map",
  "/moderation",
  "/moderator-invite",
  "/news",
  "/onboarding",
  "/profile",
  "/profiles",
  "/request-issue",
  "/requests",
  "/rooms",
  "/settings",
  "/video-updates",
];

const authRoutePrefixes = [
  "/sign-in",
  "/sign-up",
  "/sso-callback",
  "/tasks",
  "/waitlist",
];

function matchesPrefix(pathname: string, prefix: string) {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

export function isProtectedAppPathname(pathname: string) {
  if (authRoutePrefixes.some((prefix) => matchesPrefix(pathname, prefix))) {
    return false;
  }

  return protectedRoutePrefixes.some((prefix) => matchesPrefix(pathname, prefix));
}

export function currentPathWithSearchAndHash() {
  return `${window.location.pathname}${window.location.search}${window.location.hash}`;
}

export function signInRedirectPath(redirectPath: string) {
  return `/sign-in?redirect_url=${encodeURIComponent(redirectPath)}`;
}
