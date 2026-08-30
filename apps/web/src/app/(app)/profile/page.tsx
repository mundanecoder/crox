"use client";

import { useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";

import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";

export default function ProfilePage() {
  const { user: clerkUser, isLoaded: isClerkLoaded } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading } = useCurrentCroxUser();
  const isLoading = !isClerkLoaded || isCroxUserLoading;
  const displayName =
    clerkUser?.fullName ??
    clerkUser?.firstName ??
    croxUser?.display_name ??
    croxUser?.username ??
    "Crox user";
  const email = clerkUser?.primaryEmailAddress?.emailAddress ?? croxUser?.email ?? "";
  const joinedAt = clerkUser?.createdAt
    ? new Intl.DateTimeFormat("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      }).format(clerkUser.createdAt)
    : "New member";

  if (isLoading) {
    return <ProfileSkeleton />;
  }

  return (
    <>
      <header className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="h-28 rounded-xl bg-muted/22 ring-1 ring-border/20 dark:ring-white/8" />
        <div className="-mt-9 flex flex-wrap items-end justify-between gap-4 px-2">
          <div className="min-w-0">
            <UserAvatar
              imageUrl={clerkUser?.imageUrl}
              name={displayName}
              size="xl"
              className="ring-4 ring-background"
            />
            <div className="mt-4 min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="truncate font-serif text-3xl font-semibold">
                  {displayName}
                </h1>
                <Icon
                  icon="material-symbols:verified-user-rounded"
                  className="size-5 shrink-0 text-brand"
                  aria-hidden="true"
                />
              </div>
              <p className="truncate text-sm font-semibold text-muted-foreground">
                {email || "Signed in Crox user"}
              </p>
            </div>
          </div>
          <Button variant="secondary" asChild>
            <Link href="/settings">Edit profile</Link>
          </Button>
        </div>

        <div className="mt-4 grid gap-2 sm:grid-cols-3">
          <ProfileFact
            icon="material-symbols:workspace-premium-rounded"
            label="Role"
            value={roleLabel(croxUser?.platform_role)}
          />
          <ProfileFact
            icon="material-symbols:event-rounded"
            label="Joined"
            value={joinedAt}
          />
          <ProfileFact
            icon="material-symbols:admin-panel-settings-rounded"
            label="Status"
            value={croxUser?.onboarding_completed_at ? "Onboarded" : "Setup pending"}
          />
        </div>
      </header>

      <section className="grid grid-cols-3 border-b border-border/35 text-center text-sm font-bold dark:border-white/8">
        <button className="border-b-2 border-brand px-4 py-3 text-brand">Activity</button>
        <button className="px-4 py-3 text-muted-foreground hover:text-foreground">Evidence</button>
        <button className="px-4 py-3 text-muted-foreground hover:text-foreground">Credits</button>
      </section>

      <section className="space-y-4 px-4 py-5 pb-24">
        <div className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex items-start gap-3">
            <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
              <Icon icon="material-symbols:add-location-alt-rounded" className="size-4" aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-sm font-semibold">Your civic activity starts here.</h2>
              <p className="mt-1 text-sm leading-6 text-muted-foreground">
                Requests, evidence, watched rooms, and affected-room markers will
                appear here as you use Crox.
              </p>
              <Button className="mt-4 bg-brand text-primary-foreground hover:bg-brand/90" asChild>
                <Link href="/request-issue">Request an issue room</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}

function ProfileFact({
  icon,
  label,
  value,
}: {
  icon: string;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-4 text-brand" aria-hidden="true" />
      <p className="mt-2 text-sm font-bold">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{label}</p>
    </div>
  );
}

function ProfileSkeleton() {
  return (
    <>
      <header className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <Skeleton className="h-28 rounded-xl" />
        <div className="-mt-9 px-2">
          <Skeleton className="size-20 rounded-2xl ring-4 ring-background" />
          <Skeleton className="mt-4 h-8 w-56" />
          <Skeleton className="mt-2 h-4 w-72 max-w-full" />
        </div>
        <div className="mt-4 grid gap-2 sm:grid-cols-3">
          <Skeleton className="h-20" />
          <Skeleton className="h-20" />
          <Skeleton className="h-20" />
        </div>
      </header>
      <section className="px-4 py-5 pb-24">
        <Skeleton className="h-36" />
      </section>
    </>
  );
}

function roleLabel(role?: string) {
  if (role === "admin") return "Admin";
  if (role === "moderator") return "Moderator";
  return "Normal user";
}
