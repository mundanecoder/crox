import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";

// UX gate only: this keeps signed-out visitors from seeing app screens.
// Real authorization must stay at backend/resource boundaries.
const isProtectedRoute = createRouteMatcher([
  "/feed(.*)",
  "/issues(.*)",
  "/map(.*)",
  "/moderation(.*)",
  "/admin(.*)",
  "/onboarding(.*)",
  "/profile(.*)",
  "/profiles(.*)",
  "/request-issue(.*)",
  "/requests(.*)",
  "/settings(.*)",
]);

export default clerkMiddleware(async (auth, request) => {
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
