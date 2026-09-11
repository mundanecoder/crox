"use client";

import { useAuth } from "@clerk/nextjs";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import type { ReactNode } from "react";

import {
  AccountGateError,
  AccountGateSkeleton,
} from "@/components/app/loading-skeletons";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";

export function AppOnboardingGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { isLoaded: isAuthLoaded, isSignedIn } = useAuth();
  const { user, isLoading, error, refresh } = useCurrentCroxUser();
  const mustCompleteOnboarding =
    Boolean(user) && !user?.onboarding_completed_at;

  useEffect(() => {
    if (mustCompleteOnboarding) {
      router.replace("/onboarding");
    }
  }, [mustCompleteOnboarding, router]);

  if (!isAuthLoaded || !isSignedIn || isLoading || mustCompleteOnboarding) {
    return <AccountGateSkeleton />;
  }

  if (error) {
    return <AccountGateError onRetry={refresh} />;
  }

  return children;
}
