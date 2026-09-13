import { TaskChooseOrganization } from "@clerk/nextjs";

import {
  ClerkAuthSurface,
  clerkCroxAppearance,
} from "@/components/auth/clerk-auth-surface";

export default function ChooseOrganizationTaskPage() {
  return (
    <ClerkAuthSurface
      eyebrow="Account setup"
      title="Choose your Croxz workspace."
      description="Finish the required account step, then continue into Croxz with the correct access context."
    >
      <TaskChooseOrganization
        redirectUrlComplete="/feed"
        appearance={clerkCroxAppearance}
      />
    </ClerkAuthSurface>
  );
}
