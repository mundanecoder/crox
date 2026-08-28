import { readFileSync } from "node:fs";

const source = readFileSync("apps/web/src/proxy.ts", "utf8");

// These routes render signed-in app surfaces. This test protects the UX gate.
// Backend/resource authorization remains the security boundary.
const requiredProtectedRoutes = [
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
];

const missing = requiredProtectedRoutes.filter((route) => !source.includes(route));

if (!source.includes("createRouteMatcher")) {
  throw new Error("apps/web/src/proxy.ts must use createRouteMatcher.");
}

if (!source.includes("auth.protect()")) {
  throw new Error("apps/web/src/proxy.ts must call auth.protect().");
}

if (missing.length > 0) {
  throw new Error(`Missing protected routes: ${missing.join(", ")}`);
}

console.log("web auth routes ok");
