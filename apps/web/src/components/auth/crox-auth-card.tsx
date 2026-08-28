"use client";

import { Show, useSignIn, useSignUp } from "@clerk/nextjs";
import { ArrowRight, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type CroxAuthCardProps = {
  mode: "sign-in" | "sign-up";
};

const issueSnapshots = [
  "Flood relief",
  "Exam fraud",
  "School repair",
  "Public funds",
  "Health access",
  "Water safety",
];

export function CroxAuthCard({ mode }: CroxAuthCardProps) {
  const isSignUp = mode === "sign-up";
  const { signIn } = useSignIn();
  const { signUp } = useSignUp();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isRedirecting, setIsRedirecting] = useState(false);

  async function continueWithGoogle() {
    setErrorMessage(null);
    setIsRedirecting(true);

    try {
      const authResource = isSignUp ? signUp : signIn;

      if (!authResource) {
        setIsRedirecting(false);
        return;
      }

      await authResource.sso({
        strategy: "oauth_google",
        redirectUrl: "/feed",
        redirectCallbackUrl: "/sso-callback",
      });
    } catch {
      setIsRedirecting(false);
      setErrorMessage("Google sign-in could not start. Try again.");
    }
  }

  return (
    <main className="relative isolate flex min-h-screen items-center justify-center overflow-hidden bg-background px-4 py-16 text-foreground">
      <div className="absolute inset-0 -z-10 bg-[radial-gradient(circle_at_50%_0%,color-mix(in_oklch,var(--primary)_22%,transparent),transparent_38%),linear-gradient(180deg,transparent,rgba(0,0,0,.34))]" />
      <div className="absolute inset-0 -z-10 opacity-[0.08] [background-image:linear-gradient(to_right,currentColor_1px,transparent_1px),linear-gradient(to_bottom,currentColor_1px,transparent_1px)] [background-size:44px_44px]" />

      <div className="grid w-full max-w-5xl gap-8 lg:grid-cols-[1.05fr_.95fr] lg:items-center">
        <section className="space-y-8">
          <Link href="/" className="inline-flex items-center gap-2 text-xl font-bold">
            <span className="flex size-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-md">
              <ShieldCheck className="size-4" aria-hidden="true" />
            </span>
            Crox
          </Link>

          <div className="space-y-5">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-primary">
              Civic action network
            </p>
            <h1 className="font-serif text-4xl font-bold leading-[0.95] text-balance sm:text-5xl lg:text-6xl">
              By the people, for the people.
            </h1>
            <p className="max-w-xl text-base leading-7 text-muted-foreground">
              Join public issue rooms where evidence, affected people, expert
              help, legal routes, and moderator review stay connected.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {issueSnapshots.map((item) => (
              <span
                key={item}
                className="rounded-full border border-border/70 bg-background/50 px-3 py-1 text-xs font-semibold text-muted-foreground"
              >
                {item}
              </span>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-border/65 bg-background/78 p-6 shadow-2xl backdrop-blur-xl dark:border-white/10">
          <div className="space-y-6">
            <div className="space-y-2">
              <p className="text-sm font-semibold text-primary">
                {isSignUp ? "Create your Crox account" : "Continue to Crox"}
              </p>
              <h2 className="text-2xl font-bold">
                {isSignUp
                  ? "Start as a normal user. Earn trust through useful action."
                  : "Sign in and continue where your issue work left off."}
              </h2>
              <p className="text-sm leading-6 text-muted-foreground">
                Google is used only for login. Crox roles, credits, issue
                permissions, and verification are managed separately inside the
                platform.
              </p>
            </div>

            <Show
              when="signed-out"
              fallback={
                <div className="flex flex-col gap-3 rounded-xl border border-border/60 bg-muted/40 p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-sm font-semibold">You are signed in.</p>
                    <p className="text-xs text-muted-foreground">
                      Continue to your civic feed or open your profile.
                    </p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <Button size="sm" variant="secondary" asChild>
                      <Link href="/profile">Profile</Link>
                    </Button>
                    <Button size="sm" asChild>
                      <Link href="/feed">Open Feed</Link>
                    </Button>
                  </div>
                </div>
              }
            >
              <div className="space-y-3">
                <Button
                  type="button"
                  className="h-12 w-full justify-between px-4"
                  disabled={isRedirecting}
                  onClick={continueWithGoogle}
                >
                  {isRedirecting ? "Opening Google..." : "Continue with Google"}
                  <ArrowRight className="size-4" aria-hidden="true" />
                </Button>

                {errorMessage ? (
                  <p className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs font-medium text-destructive">
                    {errorMessage}
                  </p>
                ) : null}

                <Button variant="secondary" className="h-12 w-full" asChild>
                  <Link href={isSignUp ? "/sign-in" : "/sign-up"}>
                    {isSignUp
                      ? "Already have an account? Sign in"
                      : "New here? Create an account"}
                  </Link>
                </Button>
              </div>
            </Show>

            <div className="grid gap-3 border-t border-border/60 pt-5 text-xs text-muted-foreground">
              {[
                "Every new account starts as a normal user.",
                "Special roles are reviewed later.",
                "Posts must stay connected to public issue rooms.",
              ].map((item) => (
                <div key={item} className="flex items-center gap-2">
                  <span
                    className={cn(
                      "size-1.5 rounded-full bg-primary shadow-[0_0_12px_var(--primary)]",
                    )}
                  />
                  {item}
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
