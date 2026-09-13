import { TaskSetupMFA } from "@clerk/nextjs";

import {
  ClerkAuthSurface,
  clerkCroxAppearance,
} from "@/components/auth/clerk-auth-surface";

export default function SetupMfaTaskPage() {
  return (
    <ClerkAuthSurface
      eyebrow="Account security"
      title="Secure your Croxz account."
      description="Set up the required security step, then continue back to Croxz."
    >
      <TaskSetupMFA
        redirectUrlComplete="/feed"
        appearance={clerkCroxAppearance}
      />
    </ClerkAuthSurface>
  );
}
