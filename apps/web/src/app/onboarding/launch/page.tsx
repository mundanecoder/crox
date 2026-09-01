import { auth } from "@clerk/nextjs/server";

import { CroxOnboardingLaunch } from "@/components/onboarding/crox-onboarding-launch";

export default async function OnboardingLaunchPage() {
  await auth.protect();

  return <CroxOnboardingLaunch />;
}
