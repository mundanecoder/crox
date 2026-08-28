"use client";

import { Show, SignInButton, useClerk, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import { can, type CroxPermission } from "@/lib/crox-permissions";
import { cn } from "@/lib/utils";

const baseNavItems = [
  { href: "/feed", label: "Feed", icon: "material-symbols:home-rounded" },
  { href: "/map", label: "Map", icon: "material-symbols:map-rounded" },
  { href: "/issues/assam-flood-response", label: "Rooms", icon: "material-symbols:forum-rounded" },
  { href: "/requests", label: "Requests", icon: "material-symbols:assignment-rounded" },
  { href: "/profile", label: "Profile", icon: "material-symbols:person-rounded" },
  { href: "/settings", label: "Settings", icon: "material-symbols:settings-rounded" },
] satisfies Array<{
  href: string;
  label: string;
  icon: string;
}>;

const roleNavItems = [
  {
    href: "/moderation",
    label: "Moderation",
    icon: "material-symbols:verified-user-rounded",
    permission: "issue_request:view_queue",
  },
  {
    href: "/admin",
    label: "Admin",
    icon: "material-symbols:manage-accounts-rounded",
    permission: "admin:manage_roles",
  },
] satisfies Array<{
  href: string;
  label: string;
  icon: string;
  permission?: CroxPermission;
}>;

export function CroxAppShell({
  children,
  rightRail,
}: {
  children: ReactNode;
  rightRail?: ReactNode;
}) {
  const pathname = usePathname();
  const { user: croxUser } = useCurrentCroxUser();
  const visibleRoleNavItems = roleNavItems.filter((item) =>
    can(croxUser, item.permission),
  );
  const mobileNavItems = baseNavItems.slice(0, 5);

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto grid min-h-screen w-full max-w-[1280px] grid-cols-1 lg:grid-cols-[13.5rem_minmax(0,1fr)] xl:grid-cols-[13.5rem_minmax(0,40rem)_19rem]">
        <aside className="sticky top-0 z-30 hidden h-screen border-r border-border/35 bg-background/88 px-3 py-4 backdrop-blur-xl lg:block dark:border-white/8">
          <Link href="/" className="mb-7 inline-flex h-9 items-center gap-2 px-1 text-[15px] font-semibold">
            <span className="flex size-8 items-center justify-center rounded-lg bg-brand text-primary-foreground">
              <Icon icon="material-symbols:verified-user-rounded" className="size-4 shrink-0" aria-hidden="true" />
            </span>
            Crox
          </Link>

          <nav className="space-y-1">
            {baseNavItems.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex h-10 items-center gap-2.5 rounded-lg px-3 text-[13px] font-semibold transition",
                    active
                      ? "bg-brand text-primary-foreground"
                      : "text-muted-foreground hover:bg-muted/55 hover:text-foreground",
                  )}
                >
                  <Icon icon={item.icon} className="size-4 shrink-0" aria-hidden="true" />
                  {item.label}
                </Link>
              );
            })}
            {visibleRoleNavItems.length > 0 ? (
              <div className="mt-4 space-y-1 border-t border-border/25 pt-4 dark:border-white/8">
                {visibleRoleNavItems.map((item) => {
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={cn(
                        "flex h-10 items-center gap-2.5 rounded-lg px-3 text-[13px] font-semibold transition",
                        active
                          ? "bg-brand text-primary-foreground"
                          : "text-muted-foreground hover:bg-muted/55 hover:text-foreground",
                      )}
                    >
                      <Icon icon={item.icon} className="size-4 shrink-0" aria-hidden="true" />
                      {item.label}
                    </Link>
                  );
                })}
              </div>
            ) : null}
          </nav>

          <Button size="sm" className="mt-5 w-full rounded-lg bg-brand text-primary-foreground hover:bg-brand/90" asChild>
            <Link href="/request-issue">
              <Icon icon="material-symbols:add-rounded" className="size-4 shrink-0" aria-hidden="true" />
              Request issue
            </Link>
          </Button>
        </aside>

        <section className="min-w-0 border-r border-border/35 dark:border-white/8">
          <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border/35 bg-background/88 px-4 backdrop-blur-xl lg:hidden dark:border-white/8">
            <Link href="/" className="inline-flex items-center gap-2 text-base font-bold">
              <span className="flex size-8 items-center justify-center rounded-lg bg-brand text-primary-foreground">
                <Icon icon="material-symbols:verified-user-rounded" className="size-4" aria-hidden="true" />
              </span>
              Crox
            </Link>
            <div className="flex items-center gap-2">
              <Button size="sm" variant="ghost" aria-label="Search">
                <Icon icon="material-symbols:search-rounded" className="size-4" aria-hidden="true" />
              </Button>
              <Button size="sm" variant="ghost" aria-label="Notifications">
                <Icon icon="material-symbols:notifications-rounded" className="size-4" aria-hidden="true" />
              </Button>
            </div>
          </header>

          {children}
        </section>

        <aside className="sticky top-0 hidden h-screen overflow-y-auto bg-background/72 px-5 py-5 backdrop-blur-xl xl:block">
          <div className="mb-5 flex items-center justify-end">
            <Show
              when="signed-in"
              fallback={
                <SignInButton mode="redirect" forceRedirectUrl="/feed">
                  <Button size="sm" variant="secondary">
                    Sign in
                  </Button>
                </SignInButton>
            }
          >
              <CroxAccountMenu />
          </Show>
          </div>
          {rightRail}
        </aside>

        <nav className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-border/35 bg-background/92 px-2 py-2 backdrop-blur-xl lg:hidden dark:border-white/8">
          {mobileNavItems.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex flex-col items-center gap-1 rounded-xl px-2 py-2 text-[10px] font-semibold transition",
                  active ? "text-brand" : "text-muted-foreground",
                )}
              >
                <Icon icon={item.icon} className="size-4 shrink-0" aria-hidden="true" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </main>
  );
}

function CroxAccountMenu() {
  const { signOut } = useClerk();
  const { user } = useUser();
  const [isOpen, setIsOpen] = useState(false);
  const displayName = user?.fullName ?? user?.firstName ?? "Crox user";
  const email = user?.primaryEmailAddress?.emailAddress ?? "Signed in";
  const initials = displayName
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setIsOpen((value) => !value)}
        className="flex h-9 items-center gap-2 rounded-lg bg-muted/35 pl-1 pr-2.5 text-left ring-1 ring-border/25 transition hover:bg-muted/55 dark:ring-white/8"
        aria-expanded={isOpen}
        aria-label="Open account menu"
      >
        <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-brand text-[11px] font-black text-primary-foreground">
          {initials || "C"}
        </span>
        <span className="hidden max-w-28 truncate text-xs font-bold 2xl:block">
          {displayName}
        </span>
        <Icon icon="material-symbols:keyboard-arrow-down-rounded" className="size-3.5 text-muted-foreground" aria-hidden="true" />
      </button>

      {isOpen ? (
        <div className="absolute right-0 top-11 z-50 w-64 overflow-hidden rounded-xl bg-popover shadow-xl ring-1 ring-border/35 dark:ring-white/10">
          <div className="border-b border-border/25 p-3 dark:border-white/8">
            <div className="flex items-center gap-3">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand text-xs font-black text-primary-foreground">
                {initials || "C"}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-[13px] font-semibold">{displayName}</span>
                <span className="mt-0.5 block truncate text-xs text-muted-foreground">
                  {email}
                </span>
              </span>
            </div>
          </div>

          <div className="p-2">
            <Link
              href="/profile"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-semibold transition hover:bg-muted/45"
            >
              <Icon icon="material-symbols:person-rounded" className="size-4 text-brand" aria-hidden="true" />
              View civic profile
            </Link>
            <Link
              href="/settings"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-semibold transition hover:bg-muted/45"
            >
              <Icon icon="material-symbols:settings-rounded" className="size-4 text-brand" aria-hidden="true" />
              Settings and theme
            </Link>
          </div>

          <div className="border-t border-border/25 p-2 dark:border-white/8">
            <button
              type="button"
              onClick={() => void signOut({ redirectUrl: "/" })}
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-[13px] font-semibold text-destructive transition hover:bg-destructive/10"
            >
              <Icon icon="material-symbols:logout-rounded" className="size-4" aria-hidden="true" />
              Log out
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
