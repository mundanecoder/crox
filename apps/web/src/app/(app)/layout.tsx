import { AppOnboardingGate } from "@/components/app/app-onboarding-gate";
import { CroxAppShell } from "@/components/app/crox-app-shell";
import { RightRail } from "@/components/app/right-rail";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <AppOnboardingGate>
      <CroxAppShell rightRail={<RightRail />}>{children}</CroxAppShell>
    </AppOnboardingGate>
  );
}
