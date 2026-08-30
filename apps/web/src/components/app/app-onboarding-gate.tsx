"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import type { ReactNode } from "react";

import { AccountGateSkeleton } from "@/components/app/loading-skeletons";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";

export function AppOnboardingGate({ children }: { children: ReactNode }) {
  const router = useRouter();
  const { user, isLoading } = useCurrentCroxUser();
  const mustCompleteOnboarding =
    Boolean(user) && !user?.onboarding_completed_at;

  useEffect(() => {
    if (mustCompleteOnboarding) {
      router.replace("/onboarding");
    }
  }, [mustCompleteOnboarding, router]);

  if (isLoading || mustCompleteOnboarding) {
    return <AccountGateSkeleton />;
  }

  return children;
}
