"use client";

import { Show, SignInButton, SignUpButton, useClerk, useUser } from "@clerk/nextjs";
import {
  ChevronDown,
  EllipsisVertical,
  LogOut,
  Menu,
  Palette,
  Settings,
  ShieldCheck,
  User,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { siteConfig } from "@/config/site";

import { Button } from "../../ui/button";

export default function Navbar({
  onChangeTheme,
}: {
  onChangeTheme?: () => void;
}) {
  const [isOptionsOpen, setIsOptionsOpen] = useState(false);

  function openThemeCustomizer() {
    onChangeTheme?.();
    setIsOptionsOpen(false);
  }

  return (
    <header className="sticky top-0 z-50 -mb-4 px-4 pb-4">
      <div className="fade-bottom bg-background/15 absolute left-0 h-24 w-full backdrop-blur-lg" />
      <div className="relative mx-auto max-w-container">
        <nav className="flex h-16 items-center justify-between rounded-b-xl border-x border-b border-border/55 bg-background/82 px-4 shadow-md backdrop-blur-xl dark:border-white/10 dark:bg-background/86">
          <a href={siteConfig.url} className="flex items-center gap-2 text-xl font-bold text-foreground">
            <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground shadow-md">
              <ShieldCheck className="size-4" aria-hidden="true" />
            </span>
            {siteConfig.name}
          </a>

          <div className="hidden items-center gap-6 md:flex">
            {siteConfig.nav.map((item) => (
              <a
                key={item.href}
                href={item.href}
                className="text-sm font-medium text-foreground/65 transition-colors hover:text-foreground"
              >
                {item.text}
              </a>
            ))}
            <Show when="signed-in">
              <Link
                href="/feed"
                className="text-sm font-semibold text-brand transition-colors hover:text-foreground"
              >
                Feed
              </Link>
            </Show>
          </div>

          <div className="hidden items-center gap-3 sm:flex">
            <Show when="signed-out">
              <SignInButton mode="redirect" forceRedirectUrl="/feed">
                <button className="text-sm font-medium text-foreground/85 transition hover:text-foreground">
                  Sign in
                </button>
              </SignInButton>
              <SignUpButton mode="redirect" forceRedirectUrl="/feed">
                <Button size="sm" className="h-10 px-4 text-xs">
                  Get Started
                </Button>
              </SignUpButton>
            </Show>
            <Show when="signed-in">
              <Button size="sm" className="h-10 px-4 text-xs" asChild>
                <Link href="/feed">Open Feed</Link>
              </Button>
              <CroxNavbarAccountMenu />
            </Show>
            <div className="relative">
              <button
                type="button"
                aria-label="Open more options"
                title="More options"
                aria-expanded={isOptionsOpen}
                onClick={() => setIsOptionsOpen((value) => !value)}
                className="flex size-10 items-center justify-center rounded-lg text-foreground/70 ring-1 ring-border/35 transition hover:bg-muted/70 hover:text-foreground dark:ring-white/10"
              >
                <EllipsisVertical className="size-5" aria-hidden="true" />
              </button>

              {isOptionsOpen ? (
                <div className="absolute right-0 top-12 w-44 rounded-xl bg-background/95 p-1.5 shadow-2xl ring-1 ring-border/35 backdrop-blur-xl dark:ring-white/10">
                  <button
                    type="button"
                    onClick={openThemeCustomizer}
                    className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs font-semibold text-foreground transition hover:bg-muted/70"
                  >
                    <Palette className="size-4 text-brand" aria-hidden="true" />
                    Change theme
                  </button>
                </div>
              ) : null}
            </div>
          </div>

          <Button variant="ghost" size="sm" className="md:hidden" aria-label="Open menu">
            <Menu className="size-5" aria-hidden="true" />
          </Button>
        </nav>
      </div>
    </header>
  );
}

function CroxNavbarAccountMenu() {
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
        className="flex h-10 items-center gap-2 rounded-xl bg-muted/35 pl-1.5 pr-2 text-left ring-1 ring-border/25 transition hover:bg-muted/55 dark:ring-white/8"
        aria-label="Open account menu"
        aria-expanded={isOpen}
      >
        <span className="flex size-7 items-center justify-center rounded-lg bg-brand text-[10px] font-black text-primary-foreground">
          {initials || "C"}
        </span>
        <ChevronDown className="size-3.5 text-muted-foreground" aria-hidden="true" />
      </button>

      {isOpen ? (
        <div className="absolute right-0 top-12 z-50 w-64 overflow-hidden rounded-2xl bg-popover shadow-2xl ring-1 ring-border/35 dark:ring-white/10">
          <div className="border-b border-border/25 p-3 dark:border-white/8">
            <p className="truncate text-sm font-bold">{displayName}</p>
            <p className="mt-0.5 truncate text-xs text-muted-foreground">{email}</p>
          </div>
          <div className="p-1.5">
            <Link
              href="/profile"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold transition hover:bg-muted/45"
            >
              <User className="size-4 text-brand" aria-hidden="true" />
              Civic profile
            </Link>
            <Link
              href="/settings"
              onClick={() => setIsOpen(false)}
              className="flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold transition hover:bg-muted/45"
            >
              <Settings className="size-4 text-brand" aria-hidden="true" />
              Settings
            </Link>
            <button
              type="button"
              onClick={() => void signOut({ redirectUrl: "/" })}
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-xs font-bold text-destructive transition hover:bg-destructive/10"
            >
              <LogOut className="size-4" aria-hidden="true" />
              Log out
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
