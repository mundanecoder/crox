"use client";

import { useAuth } from "@clerk/nextjs";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import type { ReactNode } from "react";

import {
  AccountGateError,
  AccountGateSkeleton,
} from "@/components/app/loading-skeletons";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  currentPathWithSearchAndHash,
  isProtectedAppPathname,
  signInRedirectPath,
} from "@/lib/protected-navigation";

const onboardingExemptRoutes = [
  "/onboarding",
  "/sign-in",
  "/sign-up",
  "/sso-callback",
  "/tasks",
  "/waitlist",
];

function isOnboardingExemptRoute(pathname: string) {
  return onboardingExemptRoutes.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`),
  );
}

export function OnboardingRouteGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { isLoaded, isSignedIn } = useAuth();
  const { user, isLoading, error, refresh } = useCurrentCroxUser();
  const isExemptRoute = isOnboardingExemptRoute(pathname);
  const mustCompleteOnboarding =
    Boolean(user) && !user?.onboarding_completed_at;
  const shouldRedirectToOnboarding =
    isLoaded && isSignedIn && mustCompleteOnboarding && !isExemptRoute;
  const shouldRedirectToSignIn =
    isLoaded && !isSignedIn && isProtectedAppPathname(pathname);

  useEffect(() => {
    if (shouldRedirectToSignIn) {
      window.location.replace(signInRedirectPath(currentPathWithSearchAndHash()));
      return;
    }

    if (shouldRedirectToOnboarding) {
      router.replace("/onboarding");
    }
  }, [router, shouldRedirectToOnboarding, shouldRedirectToSignIn]);

  if (shouldRedirectToSignIn) {
    return <AccountGateSkeleton />;
  }

  if (!isLoaded || !isSignedIn || isExemptRoute) {
    return children;
  }

  if (isLoading || shouldRedirectToOnboarding) {
    return <AccountGateSkeleton />;
  }

  if (error) {
    return <AccountGateError onRetry={refresh} />;
  }

  return children;
}
