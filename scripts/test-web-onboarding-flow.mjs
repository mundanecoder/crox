import { readFileSync } from "node:fs";

const files = {
  authCard: readFileSync("apps/web/src/components/auth/crox-auth-card.tsx", "utf8"),
  navbar: readFileSync("apps/web/src/components/sections/navbar/default.tsx", "utf8"),
  ssoCallback: readFileSync("apps/web/src/app/sso-callback/page.tsx", "utf8"),
  appLayout: readFileSync("apps/web/src/app/(app)/layout.tsx", "utf8"),
  onboarding: readFileSync("apps/web/src/components/onboarding/crox-onboarding.tsx", "utf8"),
};

const failures = [];

if (files.authCard.includes('redirectUrl: "/onboarding"')) {
  failures.push("OAuth start must not force every sign-in to /onboarding.");
}

if (files.navbar.includes('forceRedirectUrl="/onboarding"')) {
  failures.push("Marketing nav sign-in/sign-up must not force returning users to /onboarding.");
}

if (
  !files.ssoCallback.includes('signInFallbackRedirectUrl="/feed"') ||
  !files.ssoCallback.includes('signUpFallbackRedirectUrl="/feed"')
) {
  failures.push("SSO callback should fall back to /feed; the app gate decides onboarding.");
}

if (
  !files.appLayout.includes("<AppOnboardingGate>") ||
  !files.appLayout.includes("<CroxAppShell")
) {
  failures.push("Protected app layout must wrap the app shell in AppOnboardingGate.");
}

if (
  !files.onboarding.includes("onboarding_completed_at") ||
  !files.onboarding.includes('router.replace("/feed")')
) {
  failures.push("Onboarding page must redirect already-completed users to /feed.");
}

if (failures.length > 0) {
  throw new Error(failures.join("\n"));
}

console.log("web onboarding flow ok");
