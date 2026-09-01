import { auth } from "@clerk/nextjs/server";
import type { ReactNode } from "react";

import { AppOnboardingGate } from "@/components/app/app-onboarding-gate";
import { CroxAppShell } from "@/components/app/crox-app-shell";
import { RightRail } from "@/components/app/right-rail";

export default async function AppLayout({ children }: { children: ReactNode }) {
  await auth.protect();

  return (
    <AppOnboardingGate>
      <CroxAppShell rightRail={<RightRail />}>{children}</CroxAppShell>
    </AppOnboardingGate>
  );
}
