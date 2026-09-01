import { auth } from "@clerk/nextjs/server";

import { CroxOnboarding } from "@/components/onboarding/crox-onboarding";

export default async function OnboardingPage() {
  await auth.protect();

  return <CroxOnboarding />;
}
