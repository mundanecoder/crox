import { TaskResetPassword } from "@clerk/nextjs";

import {
  ClerkAuthSurface,
  clerkCroxAppearance,
} from "@/components/auth/clerk-auth-surface";

export default function ResetPasswordTaskPage() {
  return (
    <ClerkAuthSurface
      eyebrow="Account security"
      title="Reset your password."
      description="Complete this security step before returning to your Croxz feed."
    >
      <TaskResetPassword
        redirectUrlComplete="/feed"
        appearance={clerkCroxAppearance}
      />
    </ClerkAuthSurface>
  );
}
