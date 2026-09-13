import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";

// UX gate only: this keeps signed-out visitors from seeing app screens.
// Real authorization must stay at backend/resource boundaries.
const isProtectedRoute = createRouteMatcher([
  "/feed(.*)",
  "/map(.*)",
  "/moderation(.*)",
  "/moderator-invite(.*)",
  "/admin(.*)",
  "/creels(.*)",
  "/news(.*)",
  "/onboarding(.*)",
  "/profile",
  "/profiles(.*)",
  "/request-issue(.*)",
  "/requests(.*)",
  "/rooms(.*)",
  "/settings(.*)",
  "/video-updates(.*)",
]);

const isPublicMapAssetRoute = createRouteMatcher(["/maps(.*)"]);

export default clerkMiddleware(async (auth, request) => {
  if (isPublicMapAssetRoute(request)) {
    return;
  }

  if (isProtectedRoute(request)) {
    await auth.protect();
  }
});

export const config = {
  matcher: [
    "/(api|trpc)(.*)",
    "/__clerk/:path*",
    "/feed(.*)",
    "/map(.*)",
    "/moderation(.*)",
    "/moderator-invite(.*)",
    "/admin(.*)",
    "/creels(.*)",
    "/news(.*)",
    "/onboarding(.*)",
    "/profile",
    "/profiles(.*)",
    "/request-issue(.*)",
    "/requests(.*)",
    "/rooms(.*)",
    "/settings(.*)",
    "/video-updates(.*)",
  ],
};
