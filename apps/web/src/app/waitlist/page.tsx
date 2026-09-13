import { Waitlist } from "@clerk/nextjs";

import {
  ClerkAuthSurface,
  clerkCroxAppearance,
} from "@/components/auth/clerk-auth-surface";

export default function WaitlistPage() {
  return (
    <ClerkAuthSurface
      eyebrow="Croxz access"
      title="Join the Croxz waitlist."
      description="If access is limited, leave your email here. We will open the door as moderator capacity and issue-room quality controls expand."
    >
      <Waitlist
        afterJoinWaitlistUrl="/"
        signInUrl="/sign-in"
        appearance={clerkCroxAppearance}
      />
    </ClerkAuthSurface>
  );
}
