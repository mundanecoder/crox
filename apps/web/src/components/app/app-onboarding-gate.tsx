"use client";

import { Icon } from "@iconify/react";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import type { ReactNode } from "react";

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
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <div className="flex items-center gap-3 rounded-xl bg-muted/20 px-4 py-3 text-sm font-semibold text-muted-foreground ring-1 ring-border/25 dark:ring-white/8">
          <Icon icon="material-symbols:progress-activity" className="size-5 animate-spin text-brand" aria-hidden="true" />
          Loading account
        </div>
      </div>
    );
  }

  return children;
}
