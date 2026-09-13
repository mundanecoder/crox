"use client";

import {
  ClerkDegraded,
  ClerkFailed,
  ClerkLoaded,
  ClerkLoading,
  Show,
  useClerk,
  useSignIn,
  useSignUp,
} from "@clerk/nextjs";
import {
  ArrowRight,
  CheckCircle2,
  Globe2,
  Link2,
  Loader2,
  RotateCcw,
  ShieldCheck,
  UsersRound,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { CroxLogoMark, CroxzWordmark } from "@/components/app/crox-logo-mark";
import { Button } from "@/components/ui/button";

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

const authHighlights = [
  {
    icon: UsersRound,
    title: "Open to all",
    body: "Every account starts with ordinary access.",
  },
  {
    icon: ShieldCheck,
    title: "Built on trust",
    body: "Special roles are reviewed separately.",
  },
  {
    icon: Link2,
    title: "Real-world impact",
    body: "Contributions remain connected to public issues.",
  },
];

const publicPrinciples = ["People", "Issues", "Evidence", "Action"];

export function CroxAuthCard({ mode }: CroxAuthCardProps) {
  const isSignUp = mode === "sign-up";
  const { signOut } = useClerk();
  const { signIn } = useSignIn();
  const { signUp } = useSignUp();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isRedirecting, setIsRedirecting] = useState(false);
  const isClerkReady = Boolean(signIn && signUp);

  async function continueWithGoogle() {
    setErrorMessage(null);

    if (!isClerkReady) {
      setErrorMessage("Authentication is still loading. Try again in a moment.");
      return;
    }

    setIsRedirecting(true);

    try {
      const authResource = isSignUp ? signUp : signIn;

      if (!authResource) {
        setIsRedirecting(false);
        setErrorMessage("Authentication is not ready yet. Refresh and try again.");
        return;
      }

      await authResource.sso({
        strategy: "oauth_google",
        redirectUrl: isSignUp ? "/onboarding" : "/feed",
        redirectCallbackUrl: "/sso-callback",
        oidcPrompt: "select_account",
      });
    } catch {
      setIsRedirecting(false);
      setErrorMessage("Google sign-in could not start. Try again.");
    }
  }

  function switchAccount() {
    void signOut({ redirectUrl: isSignUp ? "/sign-up" : "/sign-in" });
  }

  return (
    <main className="relative isolate min-h-screen overflow-hidden bg-[#f7f8f4] px-5 py-8 text-[#151616]">
      <div className="absolute inset-0 -z-20 bg-[linear-gradient(to_right,rgba(17,24,39,.055)_1px,transparent_1px),linear-gradient(to_bottom,rgba(17,24,39,.055)_1px,transparent_1px)] [background-size:34px_34px]" />
      <div className="absolute inset-x-0 bottom-0 -z-10 h-[38vh] min-h-72 bg-[url('/sivsagarflood.jpg')] bg-cover bg-center opacity-[0.36] grayscale [mask-image:linear-gradient(to_top,black_42%,transparent_100%)]" />
      <div className="absolute inset-x-0 bottom-0 -z-10 h-44 bg-gradient-to-t from-[#f7f8f4] via-[#f7f8f4]/80 to-transparent" />
      <div className="absolute left-[12%] bottom-16 -z-10 size-64 rounded-full bg-emerald-300/20 blur-3xl" />

      <div className="mx-auto flex min-h-[calc(100vh-4rem)] w-full max-w-6xl flex-col">
        <header className="flex items-start justify-between gap-6">
          <Link href="/" className="inline-flex items-center gap-3">
            <CroxLogoMark className="size-10 text-emerald-600" />
            <CroxzWordmark className="text-xl text-[#141615]" />
          </Link>
          <figure className="hidden max-w-52 text-right sm:block">
            <blockquote className="font-serif text-sm italic leading-5 text-[#4e5551]">
              Real change happens when people stay informed and take action
              together.
            </blockquote>
            <figcaption className="mt-2 flex items-center justify-end gap-3 text-[10px] font-bold uppercase tracking-[0.24em] text-[#7a827d]">
              <span className="h-px w-7 bg-emerald-500" />
              Croxz
            </figcaption>
          </figure>
        </header>

        <div className="grid flex-1 items-center gap-10 py-12 lg:grid-cols-[1.05fr_.95fr] lg:py-6">
          <section className="space-y-8">
            <div className="space-y-5">
              <p className="text-xs font-bold uppercase tracking-[0.38em] text-emerald-600">
              Civic action network
              </p>
              <h1 className="max-w-[11ch] font-serif text-5xl font-black leading-[0.92] tracking-normal text-balance sm:text-6xl lg:text-7xl">
                By the people, for the people.
              </h1>
              <div className="h-px w-10 bg-emerald-500" />
              <p className="max-w-md text-base leading-7 text-[#6f7674] sm:text-lg">
                Public issues need more than attention. They need evidence,
                context, and a way forward.
              </p>
            </div>

            <div className="flex max-w-sm flex-wrap gap-2">
              {issueSnapshots.map((item) => (
                <span
                  key={item}
                  className="rounded-full bg-[#e9ebe8] px-4 py-1.5 text-xs font-semibold text-[#343a38] shadow-sm"
                >
                  {item}
                </span>
              ))}
            </div>

            <div className="hidden items-end gap-6 pt-6 md:flex">
              <p className="font-serif text-2xl italic leading-7 text-[#747b77]">
                A fairer
                <br />
                tomorrow
              </p>
              <div className="space-y-1 border-l border-emerald-500/60 pl-4">
                {publicPrinciples.map((item) => (
                  <p
                    key={item}
                    className="text-[10px] font-bold uppercase tracking-[0.28em] text-[#6f7674]"
                  >
                    {item}
                  </p>
                ))}
              </div>
            </div>
          </section>

          <section className="mx-auto w-full max-w-[29rem] rounded-3xl bg-white/86 p-6 shadow-[0_24px_90px_rgba(27,35,31,.12)] ring-1 ring-black/5 backdrop-blur-xl sm:p-8">
            <div className="space-y-6">
              <div className="space-y-3">
                <p className="text-sm font-extrabold text-emerald-600">
                {isSignUp ? "Create your Croxz account" : "Continue to Croxz"}
                </p>
                <h2 className="font-serif text-4xl font-black leading-[0.95] tracking-normal text-balance text-[#151616]">
                  {isSignUp
                    ? "Create your civic account."
                    : "Pick up where your civic work left off."}
                </h2>
                <p className="text-sm leading-6 text-[#5f6764] sm:text-base">
                  {isSignUp
                    ? "Create an account to follow issues, contribute later, and stay connected to what happens next."
                    : "Sign in to follow issues, contribute evidence, access guidance, and stay connected to what happens next."}
                </p>
              </div>

              <Show
                when="signed-out"
                fallback={
                  <div className="rounded-2xl border border-emerald-100 bg-emerald-50/80 p-4">
                    <div>
                      <p className="text-sm font-extrabold text-[#151616]">
                        You are signed in.
                      </p>
                      <p className="text-xs leading-5 text-[#68706c]">
                        Continue to your civic feed or switch accounts.
                      </p>
                    </div>
                    <div className="mt-4 grid gap-2 sm:grid-cols-3">
                      <Button size="sm" variant="secondary" asChild>
                        <Link href="/profile">Profile</Link>
                      </Button>
                      <Button size="sm" className="bg-emerald-600 text-white hover:bg-emerald-700" asChild>
                        <Link href="/feed">Open Feed</Link>
                      </Button>
                      <Button type="button" size="sm" variant="secondary" onClick={switchAccount}>
                        <RotateCcw className="size-3.5" aria-hidden="true" />
                        Switch
                      </Button>
                    </div>
                  </div>
                }
              >
                <div className="space-y-3">
                  <ClerkLoading>
                    <Button
                      type="button"
                      className="h-12 w-full justify-between rounded-xl bg-emerald-600 px-5 text-white shadow-[0_14px_32px_rgba(16,185,129,.22)] hover:bg-emerald-700"
                      disabled
                    >
                      <span className="inline-flex items-center gap-3">
                        <Loader2 className="size-5 animate-spin" aria-hidden="true" />
                        Preparing secure sign-in
                      </span>
                      <ArrowRight className="size-4" aria-hidden="true" />
                    </Button>
                  </ClerkLoading>

                  <ClerkLoaded>
                    <Button
                      type="button"
                      className="h-12 w-full justify-between rounded-xl bg-emerald-600 px-5 text-white shadow-[0_14px_32px_rgba(16,185,129,.22)] hover:bg-emerald-700"
                      disabled={isRedirecting || !isClerkReady}
                      onClick={continueWithGoogle}
                    >
                      <span className="inline-flex items-center gap-3">
                        <span className="grid size-6 place-items-center rounded-full bg-white text-base font-black text-emerald-600">
                          G
                        </span>
                        {isRedirecting ? "Opening Google..." : "Continue with Google"}
                      </span>
                      {isRedirecting ? (
                        <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                      ) : (
                        <ArrowRight className="size-4" aria-hidden="true" />
                      )}
                    </Button>
                  </ClerkLoaded>

                  <Button
                    variant="secondary"
                    className="h-11 w-full rounded-xl border-[#dfe4df] bg-white text-[#151616] hover:bg-[#f1f4ef]"
                    asChild
                  >
                    <Link href={isSignUp ? "/sign-in" : "/sign-up"}>
                      {isSignUp
                        ? "Already have an account? Sign in"
                        : "New here? Create an account"}
                    </Link>
                  </Button>

                  <div className="flex items-center gap-3 py-1 text-[11px] font-bold uppercase tracking-[0.18em] text-[#9aa09d]">
                    <span className="h-px flex-1 bg-[#e1e5df]" />
                    Or
                    <span className="h-px flex-1 bg-[#e1e5df]" />
                  </div>

                  <p className="text-center text-[11px] leading-5 text-[#727a76]">
                    By continuing, you agree to Croxz account rules and privacy
                    practices.
                  </p>

                  <ClerkDegraded>
                    <p className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-700">
                      Sign-in is taking longer than expected. You can keep this
                      page open and try again.
                    </p>
                  </ClerkDegraded>

                  <ClerkFailed>
                    <p className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                      Authentication could not load. Refresh this page before
                      trying Google again.
                    </p>
                  </ClerkFailed>

                  {errorMessage ? (
                    <p className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
                      {errorMessage}
                    </p>
                  ) : null}
                </div>
              </Show>

              <div className="grid gap-0 overflow-hidden rounded-2xl bg-emerald-50/85 ring-1 ring-emerald-100 sm:grid-cols-3">
                {authHighlights.map((item) => {
                  const Icon = item.icon;

                  return (
                    <div
                      key={item.title}
                      className="border-b border-emerald-100 p-4 last:border-b-0 sm:border-b-0 sm:border-r sm:last:border-r-0"
                    >
                      <Icon className="mb-3 size-5 text-emerald-600" aria-hidden="true" />
                      <p className="text-xs font-extrabold text-[#2b302e]">
                        {item.title}
                      </p>
                      <p className="mt-1 text-[11px] leading-4 text-[#68706c]">
                        {item.body}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </section>
        </div>

        <footer className="grid gap-4 border-t border-black/5 py-5 text-xs text-[#606864] sm:grid-cols-[1fr_repeat(3,12rem)]">
          <div>
            <p className="font-extrabold text-[#151616]">Croxz</p>
            <p className="mt-1 max-w-44 leading-5">
              A more informed, more accountable tomorrow.
            </p>
          </div>
          {[
            ["Open to all", "People-powered public record"],
            ["Built on trust", "Verified context and moderation"],
            ["Issue-first", "Evidence connected to action"],
          ].map(([title, body], index) => (
            <div key={title} className="flex items-start gap-3">
              <span className="mt-0.5 grid size-8 shrink-0 place-items-center rounded-full border border-black/10 bg-white/70">
                {index === 0 ? (
                  <Globe2 className="size-4" aria-hidden="true" />
                ) : index === 1 ? (
                  <ShieldCheck className="size-4" aria-hidden="true" />
                ) : (
                  <CheckCircle2 className="size-4" aria-hidden="true" />
                )}
              </span>
              <span>
                <span className="block font-extrabold text-[#151616]">{title}</span>
                <span className="leading-5">{body}</span>
              </span>
            </div>
          ))}
        </footer>
      </div>
    </main>
  );
}
