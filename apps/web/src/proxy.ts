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
  "/onboarding(.*)",
  "/profile",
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
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    "/(api|trpc)(.*)",
    "/__clerk/:path*",
  ],
};
