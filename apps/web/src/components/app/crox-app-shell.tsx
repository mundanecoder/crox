"use client";

import { Show, SignInButton, useAuth, useClerk, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { createPortal } from "react-dom";

import { CroxLogoMark, CroxzWordmark } from "@/components/app/crox-logo-mark";
import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  type CroxNotification,
} from "@/lib/crox-notifications";
import {
  can,
  croxPublicDisplayName,
  isCroxAccountRestricted,
  type CroxPermission,
  type CroxUser,
} from "@/lib/crox-permissions";
import { cn } from "@/lib/utils";

const baseNavItems = [
  { href: "/feed", label: "Feed", icon: "material-symbols:home-rounded" },
  { href: "/news", label: "News", icon: "material-symbols:newspaper-rounded" },
  { href: "/creels", label: "Clips", icon: "material-symbols:movie-rounded" },
  { href: "/video-updates", label: "Updates", icon: "material-symbols:smart-display-rounded" },
  { href: "/map", label: "Map", icon: "material-symbols:map-rounded" },
  { href: "/rooms", label: "Rooms", icon: "material-symbols:forum-rounded" },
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

const supportLinks = [
  {
    href: "https://bondin.io/dipankar45",
    label: "Bondin",
    icon: "material-symbols:volunteer-activism-rounded",
  },
  {
    href: "https://buymeacoffee.com/dipankar45",
    label: "Buy Me a Coffee",
    icon: "material-symbols:local-cafe-rounded",
  },
] satisfies Array<{
  href: string;
  label: string;
  icon: string;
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
  const restrictionNotice = getRestrictionNotice(croxUser);
  const isAccountRestricted = isCroxAccountRestricted(croxUser);
  const canCreateIssueRequest = can(croxUser, "issue_request:create");
  const visibleRoleNavItems = roleNavItems.filter((item) =>
    can(croxUser, item.permission),
  );
  const [isMobileMoreOpen, setIsMobileMoreOpen] = useState(false);
  const mobilePrimaryNavItems = [
    baseNavItems.find((item) => item.href === "/feed"),
    baseNavItems.find((item) => item.href === "/creels"),
    {
      href: "/request-issue",
      label: "Request",
      icon: "material-symbols:add-circle-rounded",
    },
    baseNavItems.find((item) => item.href === "/rooms"),
  ].filter((item): item is (typeof baseNavItems)[number] => Boolean(item));
  const mobileMoreItems = [
    ...baseNavItems.filter(
      (item) =>
        !["/feed", "/creels", "/rooms"].includes(item.href),
    ),
    ...visibleRoleNavItems,
  ];
  const isMobileMoreActive = mobileMoreItems.some(
    (item) => pathname === item.href || pathname.startsWith(`${item.href}/`),
  );

  return (
    <main className="min-h-screen bg-background text-foreground">
      <div className="mx-auto grid min-h-screen w-full max-w-[1360px] grid-cols-1 lg:grid-cols-[12.5rem_minmax(0,1fr)_17.5rem] 2xl:grid-cols-[13.5rem_minmax(0,44rem)_20rem]">
        <aside className="sticky top-0 z-30 hidden h-screen border-r border-border/35 bg-background/88 px-3 py-4 backdrop-blur-xl lg:block dark:border-white/8">
          <Link href="/" className="mb-7 inline-flex h-9 items-center gap-2 px-1 text-[15px] font-semibold">
            <CroxLogoMark />
            <CroxzWordmark className="text-[15px]" />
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

          {!canCreateIssueRequest ? (
            <Button
              type="button"
              size="sm"
              disabled
              title={restrictionNotice?.body ?? "Issue requests are paused for launch."}
              className="mt-5 w-full rounded-lg"
            >
              <Icon
                icon={isAccountRestricted ? "material-symbols:block-rounded" : "material-symbols:lock-clock-rounded"}
                className="size-4 shrink-0"
                aria-hidden="true"
              />
              Request issue
            </Button>
          ) : (
            <Button size="sm" className="mt-5 w-full rounded-lg bg-brand text-primary-foreground hover:bg-brand/90" asChild>
              <Link href="/request-issue">
                <Icon icon="material-symbols:add-rounded" className="size-4 shrink-0" aria-hidden="true" />
                Request issue
              </Link>
            </Button>
          )}

          <div className="mt-3 rounded-lg bg-muted/18 p-2 ring-1 ring-border/20 dark:ring-white/8">
            <p className="px-1 pb-1 text-[10px] font-black uppercase tracking-[0.14em] text-muted-foreground">
              Keep Croxz alive
            </p>
            <div className="grid gap-1">
              {supportLinks.map((item) => (
                <a
                  key={item.href}
                  href={item.href}
                  target="_blank"
                  rel="noreferrer"
                  className="flex h-9 items-center gap-2 rounded-md px-2 text-[12px] font-semibold text-muted-foreground transition hover:bg-background/70 hover:text-foreground"
                >
                  <Icon
                    icon={item.icon}
                    className="size-4 shrink-0 text-brand"
                    aria-hidden="true"
                  />
                  {item.label}
                </a>
              ))}
            </div>
          </div>

        </aside>

        <section className="min-w-0 border-r border-border/35 dark:border-white/8">
          <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border/35 bg-background/88 px-4 backdrop-blur-xl lg:hidden dark:border-white/8">
            <Link href="/" className="inline-flex items-center gap-2 text-base font-bold">
              <CroxLogoMark />
              <CroxzWordmark className="text-base" />
            </Link>
            <div className="flex items-center gap-2">
              <NotificationBell />
              <Show when="signed-in">
                <CroxAccountMenu />
              </Show>
            </div>
          </header>

          {restrictionNotice ? <AccountRestrictionBanner notice={restrictionNotice} /> : null}
          {children}
        </section>

        <aside className="sticky top-0 hidden h-screen overflow-visible bg-background/72 px-4 py-5 backdrop-blur-xl lg:block 2xl:px-5">
          <div className="relative z-[90] mb-5 flex items-center justify-end gap-2">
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
              <NotificationBell />
              <CroxAccountMenu />
          </Show>
          </div>
          <div className="h-[calc(100vh-5.5rem)] overflow-y-auto">
            {rightRail}
          </div>
        </aside>

        {isMobileMoreOpen ? (
          <div className="fixed inset-0 z-40 bg-background/40 backdrop-blur-sm lg:hidden">
            <button
              type="button"
              className="absolute inset-0 cursor-default"
              aria-label="Close navigation menu"
              onClick={() => setIsMobileMoreOpen(false)}
            />
            <div className="absolute inset-x-3 bottom-[calc(env(safe-area-inset-bottom)+5.25rem)] max-h-[68svh] overflow-hidden rounded-2xl border border-border/35 bg-popover/94 shadow-2xl shadow-black/30 backdrop-blur-xl dark:border-white/10">
              <div className="flex items-center justify-between border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <p className="text-[10px] font-black uppercase tracking-[0.16em] text-brand">
                    Navigate
                  </p>
                  <h2 className="text-sm font-bold">All sections</h2>
                </div>
                <button
                  type="button"
                  onClick={() => setIsMobileMoreOpen(false)}
                  className="flex size-9 items-center justify-center rounded-full bg-muted/35 text-muted-foreground transition hover:bg-muted/55 hover:text-foreground"
                  aria-label="Close navigation menu"
                >
                  <Icon icon="material-symbols:close-rounded" className="size-5" aria-hidden="true" />
                </button>
              </div>
              <div className="grid max-h-[calc(68svh-4rem)] grid-cols-2 gap-2 overflow-y-auto p-3">
                {mobileMoreItems.map((item) => {
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setIsMobileMoreOpen(false)}
                      className={cn(
                        "flex min-h-14 items-center gap-2.5 rounded-xl px-3 text-[13px] font-bold transition",
                        active
                          ? "bg-brand text-primary-foreground"
                          : "bg-muted/22 text-muted-foreground hover:bg-muted/45 hover:text-foreground",
                      )}
                    >
                      <Icon icon={item.icon} className="size-4 shrink-0" aria-hidden="true" />
                      <span className="min-w-0 truncate">{item.label}</span>
                    </Link>
                  );
                })}
                <div className="col-span-2 rounded-xl bg-brand/10 p-2 ring-1 ring-brand/15">
                  <p className="px-1 pb-1 text-[10px] font-black uppercase tracking-[0.14em] text-brand">
                    Keep Croxz alive
                  </p>
                  <div className="grid grid-cols-2 gap-1">
                    {supportLinks.map((item) => (
                      <a
                        key={item.href}
                        href={item.href}
                        target="_blank"
                        rel="noreferrer"
                        onClick={() => setIsMobileMoreOpen(false)}
                        className="flex min-h-10 items-center gap-2 rounded-lg px-2 text-[12px] font-bold text-brand transition hover:bg-background/45"
                      >
                        <Icon
                          icon={item.icon}
                          className="size-4 shrink-0"
                          aria-hidden="true"
                        />
                        <span className="min-w-0 truncate">{item.label}</span>
                      </a>
                    ))}
                  </div>
                </div>
                {rightRail ? (
                  <div className="col-span-2 border-t border-border/25 pt-3 dark:border-white/8">
                    <p className="px-1 pb-2 text-[10px] font-black uppercase tracking-[0.14em] text-muted-foreground">
                      Context
                    </p>
                    {rightRail}
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        ) : null}

        <nav className="fixed inset-x-0 bottom-0 z-50 grid grid-cols-5 border-t border-border/35 bg-background/92 px-2 pb-[calc(env(safe-area-inset-bottom)+0.5rem)] pt-2 backdrop-blur-xl lg:hidden dark:border-white/8">
          {mobilePrimaryNavItems.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            const isRestrictedRequest =
              item.href === "/request-issue" && !canCreateIssueRequest;

            return isRestrictedRequest ? (
              <button
                key={item.href}
                type="button"
                disabled
                title={restrictionNotice?.body ?? "Issue requests are paused for launch."}
                className="flex flex-col items-center gap-1 rounded-xl px-2 py-2 text-[10px] font-semibold text-muted-foreground opacity-65"
              >
                <Icon
                  icon={isAccountRestricted ? "material-symbols:block-rounded" : "material-symbols:lock-clock-rounded"}
                  className="size-5 shrink-0"
                  aria-hidden="true"
                />
                {item.label}
              </button>
            ) : (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex flex-col items-center gap-1 rounded-xl px-2 py-2 text-[10px] font-semibold transition",
                  item.href === "/request-issue"
                    ? "bg-brand text-primary-foreground shadow-sm shadow-brand/20"
                    : active
                      ? "text-brand"
                      : "text-muted-foreground",
                )}
              >
                <Icon
                  icon={item.icon}
                  className={cn("size-4 shrink-0", item.href === "/request-issue" && "size-5")}
                  aria-hidden="true"
                />
                {item.label}
              </Link>
            );
          })}
          <button
            type="button"
            onClick={() => setIsMobileMoreOpen((current) => !current)}
            className={cn(
              "flex flex-col items-center gap-1 rounded-xl px-2 py-2 text-[10px] font-semibold transition",
              isMobileMoreOpen || isMobileMoreActive
                ? "text-brand"
                : "text-muted-foreground",
            )}
            aria-expanded={isMobileMoreOpen}
          >
            <Icon icon="material-symbols:more-horiz-rounded" className="size-4 shrink-0" aria-hidden="true" />
            More
          </button>
        </nav>
      </div>
    </main>
  );
}

type RestrictionNotice = {
  title: string;
  body: string;
  tone: "suspended" | "banned";
};

function AccountRestrictionBanner({ notice }: { notice: RestrictionNotice }) {
  return (
    <div className="border-b border-border/35 bg-background px-4 py-3 dark:border-white/8">
      <div
        className={cn(
          "flex gap-3 rounded-xl px-3 py-3 text-sm ring-1",
          notice.tone === "banned"
            ? "bg-destructive/10 text-destructive ring-destructive/20"
            : "bg-amber-500/10 text-amber-800 ring-amber-500/20 dark:text-amber-200",
        )}
      >
        <Icon
          icon={
            notice.tone === "banned"
              ? "material-symbols:gavel-rounded"
              : "material-symbols:timer-pause-rounded"
          }
          className="mt-0.5 size-5 shrink-0"
          aria-hidden="true"
        />
        <div className="min-w-0">
          <p className="font-bold">{notice.title}</p>
          <p className="mt-1 leading-5 opacity-90">{notice.body}</p>
        </div>
      </div>
    </div>
  );
}

function getRestrictionNotice(user: CroxUser | null): RestrictionNotice | null {
  if (!isCroxAccountRestricted(user)) return null;
  const reason = user?.restriction_reason || "Contact support for details.";

  if (user?.account_status === "banned") {
    return {
      title: "Your account is banned from posting.",
      body: `Reason: ${reason}`,
      tone: "banned",
    };
  }

  const until = user?.suspended_until
    ? ` until ${formatRestrictionDate(user.suspended_until)}`
    : "";

  return {
    title: `Your account is suspended${until}.`,
    body: `Reason: ${reason}`,
    tone: "suspended",
  };
}

function formatRestrictionDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

function CroxAccountMenu() {
  const { signOut } = useClerk();
  const { user } = useUser();
  const { user: croxUser } = useCurrentCroxUser();
  const triggerRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [menuPosition, setMenuPosition] = useState<{ left: number; top: number } | null>(null);
  const displayName = croxPublicDisplayName(
    croxUser,
    user?.fullName ?? user?.firstName ?? "Croxz user",
  );
  const email = croxUser?.show_email_on_profile
    ? user?.primaryEmailAddress?.emailAddress
    : null;

  function openMenu() {
    const trigger = triggerRef.current;
    if (!trigger) {
      setIsOpen((value) => !value);
      return;
    }

    const rect = trigger.getBoundingClientRect();
    const menuWidth = 288;
    setMenuPosition({
      left: Math.max(12, Math.min(window.innerWidth - menuWidth - 12, rect.right - menuWidth)),
      top: rect.bottom + 8,
    });
    setIsOpen((value) => !value);
  }

  function handleSignOut() {
    setIsOpen(false);
    void signOut({ redirectUrl: "/" });
  }

  useEffect(() => {
    if (!isOpen) return;

    function handlePointerDown(event: PointerEvent) {
      const target = event.target as Node;
      if (
        triggerRef.current?.contains(target) ||
        menuRef.current?.contains(target)
      ) {
        return;
      }
      setIsOpen(false);
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  return (
    <div ref={triggerRef} className="relative">
      <button
        type="button"
        onClick={openMenu}
        className="flex h-9 items-center gap-2 rounded-lg bg-muted/35 pl-1 pr-2.5 text-left ring-1 ring-border/25 transition hover:bg-muted/55 dark:ring-white/8"
        aria-expanded={isOpen}
        aria-label="Open account menu"
      >
        <UserAvatar imageUrl={user?.imageUrl} name={displayName} size="sm" />
        <span className="hidden max-w-28 truncate text-xs font-bold 2xl:block">
          {displayName}
        </span>
        <Icon icon="material-symbols:keyboard-arrow-down-rounded" className="size-3.5 text-muted-foreground" aria-hidden="true" />
      </button>

      {isOpen && menuPosition ? createPortal(
        <div
          ref={menuRef}
          className="fixed z-[999] w-72 max-w-[calc(100vw-1.5rem)] overflow-hidden rounded-xl bg-popover/92 shadow-xl ring-1 ring-border/35 backdrop-blur-xl dark:bg-popover/88 dark:ring-white/10"
          style={{ left: menuPosition.left, top: menuPosition.top }}
        >
          <div className="border-b border-border/25 p-3 dark:border-white/8">
            <div className="flex items-center gap-3">
              <UserAvatar imageUrl={user?.imageUrl} name={displayName} size="md" />
              <span className="min-w-0">
                <span className="block truncate text-[13px] font-semibold">{displayName}</span>
                {email ? (
                  <span className="mt-0.5 block truncate text-xs text-muted-foreground">
                    {email}
                  </span>
                ) : null}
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
              onClick={handleSignOut}
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-[13px] font-semibold text-destructive transition hover:bg-destructive/10"
            >
              <Icon icon="material-symbols:logout-rounded" className="size-4" aria-hidden="true" />
              Log out
            </button>
          </div>
        </div>,
        document.body,
      ) : null}
    </div>
  );
}

function NotificationBell() {
  const { getToken, isLoaded, isSignedIn } = useAuth();
  const triggerRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [menuPosition, setMenuPosition] = useState<{ left: number; top: number } | null>(null);
  const [items, setItems] = useState<CroxNotification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshNotifications = useCallback(async () => {
    if (!isLoaded || !isSignedIn) return;
    setIsLoading(true);
    setError(null);
    try {
      const page = await listNotifications(getToken, { limit: 8 });
      setItems(page.items);
      setUnreadCount(page.unread_count);
    } catch {
      setError("Could not load notifications.");
    } finally {
      setIsLoading(false);
    }
  }, [getToken, isLoaded, isSignedIn]);

  const positionMenu = useCallback(() => {
    const trigger = triggerRef.current;
    if (!trigger) return;

    const viewportPadding = 12;
    const menuWidth = Math.min(384, window.innerWidth - viewportPadding * 2);
    const triggerRect = trigger.getBoundingClientRect();
    const left = Math.min(
      Math.max(viewportPadding, triggerRect.right - menuWidth),
      window.innerWidth - menuWidth - viewportPadding,
    );

    setMenuPosition({ left, top: triggerRect.bottom + 8 });
  }, []);

  useEffect(() => {
    if (!isOpen) return;

    function dismissOnOutsidePointer(event: PointerEvent) {
      const target = event.target;
      if (!(target instanceof Node)) return;
      if (triggerRef.current?.contains(target) || menuRef.current?.contains(target)) return;
      setIsOpen(false);
    }

    function dismissOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    }

    positionMenu();
    window.addEventListener("resize", positionMenu);
    window.addEventListener("scroll", positionMenu, true);
    document.addEventListener("pointerdown", dismissOnOutsidePointer);
    document.addEventListener("keydown", dismissOnEscape);

    return () => {
      window.removeEventListener("resize", positionMenu);
      window.removeEventListener("scroll", positionMenu, true);
      document.removeEventListener("pointerdown", dismissOnOutsidePointer);
      document.removeEventListener("keydown", dismissOnEscape);
    };
  }, [isOpen, positionMenu]);

  async function openMenu() {
    const nextOpen = !isOpen;
    if (nextOpen) positionMenu();
    setIsOpen(nextOpen);
    if (nextOpen) {
      void refreshNotifications();
    }
  }

  async function readAll() {
    setError(null);
    try {
      await markAllNotificationsRead(getToken);
      await refreshNotifications();
    } catch {
      setError("Could not mark notifications read.");
    }
  }

  async function readOne(notification: CroxNotification) {
    if (notification.read_at) return;
    try {
      await markNotificationRead(notification.id, getToken);
      setUnreadCount((current) => Math.max(0, current - 1));
      setItems((current) =>
        current.map((item) =>
          item.id === notification.id
            ? { ...item, read_at: new Date().toISOString() }
            : item,
        ),
      );
    } catch {
      setError("Could not update notification.");
    }
  }

  return (
    <div ref={triggerRef} className="relative">
      <Button
        type="button"
        size="sm"
        variant="ghost"
        aria-label="Notifications"
        aria-expanded={isOpen}
        aria-haspopup="dialog"
        onClick={() => void openMenu()}
        className="relative cursor-pointer"
      >
        <Icon icon="material-symbols:notifications-outline-rounded" className="size-4" aria-hidden="true" />
        {unreadCount > 0 ? (
          <span className="absolute -right-0.5 -top-0.5 flex min-w-4 items-center justify-center rounded-full bg-destructive px-1 text-[10px] font-black leading-4 text-destructive-foreground">
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        ) : null}
      </Button>

      {isOpen && menuPosition ? createPortal(
        <div
          ref={menuRef}
          role="dialog"
          aria-label="Notifications"
          className="fixed z-[999] w-[24rem] max-w-[calc(100vw-1.5rem)] overflow-hidden rounded-xl bg-popover/82 shadow-2xl shadow-black/30 ring-1 ring-border/35 backdrop-blur-xl dark:bg-popover/76 dark:ring-white/10"
          style={{ left: menuPosition.left, top: menuPosition.top }}
        >
          <div className="flex items-center justify-between gap-3 border-b border-border/25 px-3 py-2.5 dark:border-white/8">
            <div>
              <p className="text-sm font-bold">Notifications</p>
              <p className="text-xs text-muted-foreground">
                {unreadCount} unread
              </p>
            </div>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              disabled={unreadCount === 0}
              onClick={() => void readAll()}
              className="h-8 cursor-pointer px-2 text-xs disabled:cursor-not-allowed"
            >
              Mark read
            </Button>
          </div>

          <div className="max-h-96 overflow-y-auto p-2">
            {!isLoaded ? (
              <div className="flex items-center gap-2 px-2 py-5 text-sm font-semibold text-muted-foreground">
                <Icon
                  icon="material-symbols:progress-activity"
                  className="size-4 animate-spin text-brand"
                  aria-hidden="true"
                />
                Checking sign-in
              </div>
            ) : null}

            {isLoaded && !isSignedIn ? (
              <p className="px-3 py-6 text-center text-sm font-medium text-muted-foreground">
                Sign in to see notifications.
              </p>
            ) : null}

            {isLoading ? (
              <div className="flex items-center gap-2 px-2 py-5 text-sm font-semibold text-muted-foreground">
                <Icon
                  icon="material-symbols:progress-activity"
                  className="size-4 animate-spin text-brand"
                  aria-hidden="true"
                />
                Loading notifications
              </div>
            ) : null}

            {error ? (
              <p className="rounded-lg bg-destructive/10 px-3 py-2 text-xs font-semibold text-destructive">
                {error}
              </p>
            ) : null}

            {isLoaded && isSignedIn && !isLoading && !error && items.length === 0 ? (
              <div className="px-4 py-8 text-center">
                <span className="mx-auto flex size-10 items-center justify-center rounded-lg bg-muted/35 text-muted-foreground">
                  <Icon icon="material-symbols:notifications-off-rounded" className="size-5" aria-hidden="true" />
                </span>
                <p className="mt-3 text-sm font-bold">No new notifications</p>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">
                  Issue updates, profile follows, and contact requests will appear here.
                </p>
              </div>
            ) : null}

            {isLoaded && isSignedIn && !isLoading && !error
              ? items.map((notification) => (
                  <Link
                    key={notification.id}
                    href={notification.href ?? "/requests"}
                    onClick={() => {
                      setIsOpen(false);
                      void readOne(notification);
                    }}
                    className="flex gap-3 rounded-lg px-3 py-2.5 text-left transition hover:bg-muted/45"
                  >
                    <span
                      className={cn(
                        "mt-1 size-2 shrink-0 rounded-full",
                        notification.read_at ? "bg-muted" : "bg-brand",
                      )}
                    />
                    <span className="min-w-0">
                      <span className="block line-clamp-1 text-sm font-bold">
                        {notification.title}
                      </span>
                      <span className="mt-0.5 block line-clamp-2 text-xs leading-5 text-muted-foreground">
                        {notification.body}
                      </span>
                      <span className="mt-1 block text-[11px] font-semibold text-muted-foreground">
                        {formatNotificationDate(notification.created_at)}
                      </span>
                    </span>
                  </Link>
                ))
              : null}
          </div>
        </div>,
        document.body,
      ) : null}
    </div>
  );
}

function formatNotificationDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
