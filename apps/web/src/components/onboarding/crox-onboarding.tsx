"use client";

import { Show, SignInButton, useAuth, useUser } from "@clerk/nextjs";
import {
  ArrowRight,
  BriefcaseBusiness,
  Check,
  ChevronLeft,
  FileText,
  MapPin,
  Megaphone,
  Newspaper,
  Scale,
  Stethoscope,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import { CroxLogoMark, CroxzWordmark } from "@/components/app/crox-logo-mark";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";
import { getIndianDistrictOptions, indianStateOptions } from "@/lib/india-states";
import { cn } from "@/lib/utils";

type StepId = "about" | "role";
type OnboardingErrorKey = "username" | "state" | "district" | "ageGroup" | "intent";

type UseChoiceId =
  | "follow"
  | "share"
  | "evidence"
  | "verify"
  | "discuss"
  | "expertise"
  | "journalism"
  | "community_support";

type UseChoice = {
  id: UseChoiceId;
  label: string;
  description: string;
  detail: string;
  icon: LucideIcon;
};

const steps: Array<{ id: StepId; label: string }> = [
  { id: "about", label: "About you" },
  { id: "role", label: "Your Croxz" },
];

const states = [...indianStateOptions, "Other state"];

const ageGroups = ["Under 18", "18-24", "25-34", "35-44", "45-60", "60+"];

const useChoices: UseChoice[] = [
  {
    id: "follow",
    label: "Follow what's happening",
    description: "Discover public issues and understand what is happening around you.",
    detail:
      "Best if you mainly want Croxz to show you local issues, public updates, and discussions near you.",
    icon: Users,
  },
  {
    id: "share",
    label: "Share what you see",
    description: "Post issues, experiences, observations, and local information.",
    detail:
      "Use this when you want to post something you saw, experienced, or noticed in your area.",
    icon: Megaphone,
  },
  {
    id: "evidence",
    label: "Contribute evidence",
    description: "Share photos, videos, documents, or other information.",
    detail:
      "Use this when you may upload photos, videos, documents, notices, links, or other supporting material.",
    icon: FileText,
  },
  {
    id: "verify",
    label: "Help verify information",
    description: "Help communities establish what is happening on the ground.",
    detail:
      "Use this if you can check ground reality, confirm details, or help separate claims from facts.",
    icon: MapPin,
  },
  {
    id: "discuss",
    label: "Join conversations",
    description: "Discuss issues and exchange perspectives with others.",
    detail:
      "Use this if you want to ask questions, add perspective, and take part in issue-room discussions.",
    icon: Scale,
  },
  {
    id: "expertise",
    label: "Share expertise",
    description: "Use professional or subject knowledge to explain public issues.",
    detail:
      "Use this if your work or long experience can help explain technical, legal, health, education, infrastructure, or other issues.",
    icon: Stethoscope,
  },
  {
    id: "journalism",
    label: "Find and tell stories",
    description: "Discover issues, people, and evidence worth reporting.",
    detail:
      "Use this if you want to find story leads, evidence, people, and public-interest patterns worth reporting.",
    icon: Newspaper,
  },
  {
    id: "community_support",
    label: "Support communities",
    description: "Volunteer, organize, or help communities work on public issues.",
    detail:
      "Use this if you can volunteer, coordinate, organize, translate, connect people, or support community action.",
    icon: BriefcaseBusiness,
  },
];

const professionalPromptChoices: UseChoiceId[] = [
  "verify",
  "expertise",
  "journalism",
  "community_support",
];

const backgroundWords = [
  "Paper leak",
  "Flood relief",
  "Fee scam",
  "Health access",
  "Public funds",
  "Water crisis",
  "Exam fraud",
  "Road safety",
  "Rights issue",
];

export function CroxOnboarding() {
  const router = useRouter();
  const { getToken, isSignedIn } = useAuth();
  const { user } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading, refresh } = useCurrentCroxUser();
  const [stepIndex, setStepIndex] = useState(0);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [hasCompletedThisSession, setHasCompletedThisSession] = useState(false);
  const [selectedUses, setSelectedUses] = useState<UseChoiceId[]>([]);
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<OnboardingErrorKey, string>>
  >({});
  const [profile, setProfile] = useState({
    username: user?.username ?? "",
    state: "",
    district: "",
    ageGroup: "",
    profession: "",
  });

  const activeStep = steps[stepIndex];
  const progress = ((stepIndex + 1) / steps.length) * 100;
  const displayName = user?.firstName ?? user?.fullName?.split(" ")[0] ?? "there";

  useEffect(() => {
    if (
      !isSaving &&
      !hasCompletedThisSession &&
      !isCroxUserLoading &&
      croxUser?.onboarding_completed_at
    ) {
      window.location.replace("/feed");
    }
  }, [
    croxUser?.onboarding_completed_at,
    hasCompletedThisSession,
    isCroxUserLoading,
    isSaving,
    router,
  ]);

  function getStepErrors(step: StepId): Partial<Record<OnboardingErrorKey, string>> {
    const username = profile.username.trim();
    const district = profile.district.trim();

    if (step === "about") {
      return {
        ...(username.length < 2
          ? { username: "Enter a public username with at least 2 characters." }
          : {}),
        ...(!profile.state ? { state: "Choose your state." } : {}),
        ...(district.length < 2
          ? { district: "Enter your district." }
          : {}),
        ...(!profile.ageGroup ? { ageGroup: "Choose your age group." } : {}),
      };
    }

    return {
      ...(selectedUses.length === 0
        ? { intent: "Choose at least one way to use Croxz." }
        : {}),
    };
  }

  function getFirstInvalidStep() {
    return steps.findIndex((step) => Object.keys(getStepErrors(step.id)).length > 0);
  }

  function setFieldValue(nextProfile: typeof profile, clearKey?: OnboardingErrorKey) {
    setProfile(nextProfile);
    if (clearKey) {
      setFieldErrors((errors) => ({ ...errors, [clearKey]: undefined }));
    }
    setSaveError(null);
  }

  function validateStep(step: StepId) {
    const nextErrors = getStepErrors(step);
    setFieldErrors((errors) => ({ ...errors, ...nextErrors }));

    if (Object.keys(nextErrors).length > 0) {
      setSaveError("Complete the highlighted fields before continuing.");
      return false;
    }

    setSaveError(null);
    return true;
  }

  function goNext() {
    if (!validateStep(activeStep.id)) {
      return;
    }

    setStepIndex((value) => Math.min(value + 1, steps.length - 1));
  }

  function goBack() {
    setStepIndex((value) => Math.max(value - 1, 0));
  }

  async function completeOnboarding() {
    setSaveError(null);

    const username = profile.username.trim();
    const district = profile.district.trim();
    const profession = profile.profession.trim();
    const selectedUseLabels = useChoices
      .filter((choice) => selectedUses.includes(choice.id))
      .map((choice) => choice.label);
    const primaryUse = selectedUses[0] ?? "follow";
    const wantsProfessionalContext = selectedUses.some((choice) =>
      professionalPromptChoices.includes(choice),
    );

    const allErrors = steps.reduce<Partial<Record<OnboardingErrorKey, string>>>(
      (errors, step) => ({ ...errors, ...getStepErrors(step.id) }),
      {},
    );
    const firstInvalidStep = getFirstInvalidStep();

    if (firstInvalidStep >= 0) {
      setFieldErrors(allErrors);
      setStepIndex(firstInvalidStep);
      setSaveError("Complete the highlighted fields before entering Croxz.");
      return;
    }

    setIsSaving(true);

    try {
      if (!isSignedIn) {
        throw new Error("Sign in again to finish onboarding.");
      }

      const response = await croxApiFetch("/api/v1/users/me/onboarding", {
        method: "PUT",
        getToken,
        body: JSON.stringify({
          username,
          state: profile.state.trim(),
          district,
          age_group: profile.ageGroup.trim(),
          preferred_languages: ["English", "Hindi"],
          interest_topics: ["public-interest"],
          participation_intent: primaryUse,
          participation_intents: selectedUses,
          profession: wantsProfessionalContext ? profession || null : null,
          help_note:
            wantsProfessionalContext && profession
              ? `${profession}. Wants to use Croxz for: ${selectedUseLabels.join(", ")}.`
              : `Wants to use Croxz for: ${selectedUseLabels.join(", ")}.`,
        }),
      });

      if (!response.ok) {
        throw new Error(
          await croxApiErrorMessage(response, "Onboarding could not be saved."),
        );
      }

      setHasCompletedThisSession(true);
      await refresh();
      router.push("/onboarding/launch");
    } catch (error) {
      setSaveError(
        error instanceof Error
          ? error.message
          : "Could not reach Croxz API. Check that the backend is running and try again.",
      );
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <main className="relative isolate min-h-screen overflow-hidden bg-background text-foreground">
      <IssueBackdrop />

      <div className="relative z-10 mx-auto flex min-h-screen w-full max-w-[1280px] flex-col px-4 py-5 md:px-8 lg:py-7">
        <header className="flex items-center justify-between gap-4 rounded-2xl bg-background/58 px-4 py-3 backdrop-blur-xl ring-1 ring-border/25 dark:ring-white/8">
          <Link href="/" className="inline-flex items-center gap-2 text-lg font-bold">
            <CroxLogoMark />
            <CroxzWordmark className="text-lg" />
          </Link>
          <span className="hidden truncate text-xs font-medium text-muted-foreground sm:block">
            {user?.primaryEmailAddress?.emailAddress ?? "Google account"}
          </span>
        </header>

        <section className="mt-5 flex flex-1 flex-col">
          <Show
            when="signed-in"
            fallback={
              <div className="flex min-h-[70vh] items-center justify-center text-center">
                <div className="max-w-md space-y-4">
                  <p className="text-sm font-semibold text-brand">Sign in required</p>
                  <h1 className="font-serif text-3xl font-semibold">Continue with Google first.</h1>
                  <p className="text-sm leading-6 text-muted-foreground">
                    Croxz uses Google for login. Every new account starts as a normal user.
                  </p>
                  <SignInButton mode="redirect" forceRedirectUrl="/feed">
                    <Button>Continue with Google</Button>
                  </SignInButton>
                </div>
              </div>
            }
          >
            <div className="space-y-8">
              <div className="space-y-3">
                <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-brand transition-[width] duration-500 ease-[cubic-bezier(0.22,1,0.36,1)]"
                    style={{ width: `${progress}%` }}
                  />
                </div>
                <OnboardingStepper
                  activeIndex={stepIndex}
                  onSelect={(index) => {
                    if (index <= stepIndex || validateStep(activeStep.id)) {
                      setStepIndex(index);
                    }
                  }}
                  canSelectStep={(index) => index <= stepIndex}
                />
              </div>

              <div className="flex min-h-[620px] flex-col justify-between rounded-[1.4rem] bg-background/52 p-5 backdrop-blur-xl sm:p-7 lg:p-10">
                {activeStep.id === "about" ? (
                  <AboutStep
                    displayName={displayName}
                    profile={profile}
                    setProfile={setFieldValue}
                    errors={fieldErrors}
                  />
                ) : (
                  <RoleStep
                    selectedUses={selectedUses}
                    setSelectedUses={(uses) => {
                      setSelectedUses(uses);
                      setFieldErrors((errors) => ({ ...errors, intent: undefined }));
                      setSaveError(null);
                    }}
                    profile={profile}
                    setProfile={setFieldValue}
                    errors={fieldErrors}
                  />
                )}

                <div className="mt-10 flex flex-col gap-3 border-t border-border/20 pt-5 sm:flex-row sm:items-center sm:justify-between dark:border-white/8">
                  {saveError ? (
                    <p
                      className="text-sm font-semibold text-destructive"
                      role="alert"
                      aria-live="polite"
                    >
                      {saveError}
                    </p>
                  ) : null}
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={goBack}
                    disabled={stepIndex === 0}
                    className="justify-start"
                  >
                    <ChevronLeft className="size-4" aria-hidden="true" />
                    Back
                  </Button>

                  <div className="flex flex-col gap-3 sm:flex-row">
                    <Button variant="secondary" asChild>
                      <Link href="/">Back to home</Link>
                    </Button>
                    {activeStep.id === "role" ? (
                      <Button
                        type="button"
                        disabled={
                          isSaving ||
                          Object.keys(getStepErrors(activeStep.id)).length > 0
                        }
                        onClick={() => void completeOnboarding()}
                        className="bg-brand text-primary-foreground shadow-brand/15 hover:bg-brand/90"
                      >
                        {isSaving ? "Saving" : "Enter Croxz"}
                        <ArrowRight className="size-4" aria-hidden="true" />
                      </Button>
                    ) : (
                      <Button
                        type="button"
                        onClick={goNext}
                        disabled={Object.keys(getStepErrors(activeStep.id)).length > 0}
                        className="bg-brand text-primary-foreground shadow-brand/15 hover:bg-brand/90"
                      >
                        Continue
                        <ArrowRight className="size-4" aria-hidden="true" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </Show>
        </section>
      </div>
    </main>
  );
}

function OnboardingStepper({
  activeIndex,
  onSelect,
  canSelectStep,
}: {
  activeIndex: number;
  onSelect: (index: number) => void;
  canSelectStep: (index: number) => boolean;
}) {
  return (
    <div className="grid grid-cols-2 overflow-hidden rounded-2xl bg-background/42 p-1 ring-1 ring-border/20 dark:ring-white/8">
      {steps.map((step, index) => {
        const active = index === activeIndex;
        const complete = index < activeIndex;
        const canSelect = canSelectStep(index);

        return (
          <button
            key={step.id}
            type="button"
            onClick={() => onSelect(index)}
            disabled={!canSelect}
            aria-disabled={!canSelect}
            className={cn(
              "flex items-center justify-center gap-2 rounded-xl px-3 py-3 text-center transition",
              active
                ? "bg-brand text-primary-foreground shadow-lg shadow-brand/15"
                : "text-muted-foreground hover:bg-muted/45 hover:text-foreground",
              !canSelect ? "cursor-not-allowed opacity-55 hover:bg-transparent" : null,
            )}
          >
            <span
              className={cn(
                "flex size-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ring-1",
                active
                  ? "bg-primary-foreground text-brand ring-primary-foreground"
                    : complete
                      ? "bg-brand text-primary-foreground ring-brand"
                    : "bg-muted/50 ring-border/40",
              )}
            >
              {complete ? <Check className="size-3.5" aria-hidden="true" /> : index + 1}
            </span>
            <span className="truncate text-sm font-semibold">{step.label}</span>
          </button>
        );
      })}
    </div>
  );
}

function AboutStep({
  displayName,
  profile,
  setProfile,
  errors,
}: {
  displayName: string;
  profile: {
    username: string;
    state: string;
    district: string;
    ageGroup: string;
    profession: string;
  };
  setProfile: (
    profile: {
      username: string;
      state: string;
      district: string;
      ageGroup: string;
      profession: string;
    },
    clearKey?: OnboardingErrorKey,
  ) => void;
  errors: Partial<Record<OnboardingErrorKey, string>>;
}) {
  const [stateSearch, setStateSearch] = useState(profile.state);
  const [isStatePickerOpen, setIsStatePickerOpen] = useState(false);
  const [districtSearch, setDistrictSearch] = useState(profile.district);
  const [isDistrictPickerOpen, setIsDistrictPickerOpen] = useState(false);
  const normalizedStateSearch = stateSearch.trim().toLowerCase();
  const filteredStates = normalizedStateSearch
    ? states.filter((state) => state.toLowerCase().includes(normalizedStateSearch))
    : states;
  const districtOptions = getIndianDistrictOptions(profile.state);
  const normalizedDistrictSearch = districtSearch.trim().toLowerCase();
  const filteredDistricts = normalizedDistrictSearch
    ? districtOptions.filter((district) =>
        district.toLowerCase().includes(normalizedDistrictSearch),
      )
    : districtOptions;

  return (
    <StepFrame
      eyebrow="About you"
      title={`Hi ${displayName}, set up the basics.`}
      copy="Croxz uses this to route local issues. Choose your state, or Other state if your state is not listed. No full address, ID, or document is needed here."
    >
      <div className="mx-auto grid max-w-5xl gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Field label="Username" icon={Users} error={errors.username}>
          <input
            value={profile.username}
            onChange={(event) =>
              setProfile({ ...profile, username: event.target.value }, "username")
            }
            placeholder="yourname"
            aria-invalid={Boolean(errors.username)}
            className={cn(
              "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand",
              errors.username ? "ring-destructive/70" : null,
            )}
          />
        </Field>
        <Field label="State or UT" icon={MapPin} error={errors.state}>
          <div className="relative">
            <input
              value={stateSearch}
              onChange={(event) => {
                const nextValue = event.target.value;
                setStateSearch(nextValue);
                setIsStatePickerOpen(true);
                if (nextValue !== profile.state) {
                  setProfile({ ...profile, state: "" }, "state");
                }
              }}
              onFocus={() => setIsStatePickerOpen(true)}
              onBlur={() => setIsStatePickerOpen(false)}
              placeholder="Search state or UT"
              role="combobox"
              aria-expanded={isStatePickerOpen}
              aria-controls="onboarding-state-options"
              aria-invalid={Boolean(errors.state)}
              className={cn(
                "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand",
                errors.state ? "ring-destructive/70" : null,
              )}
            />
            {isStatePickerOpen ? (
              <div
                id="onboarding-state-options"
                role="listbox"
                className="absolute z-20 mt-2 max-h-64 w-full overflow-y-auto rounded-xl bg-background p-1 shadow-xl ring-1 ring-border/40"
              >
                {filteredStates.length ? (
                  filteredStates.map((state) => (
                    <button
                      key={state}
                      type="button"
                      role="option"
                      aria-selected={profile.state === state}
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={() => {
                        setProfile({ ...profile, state, district: "" }, "state");
                        setStateSearch(state);
                        setDistrictSearch("");
                        setIsStatePickerOpen(false);
                      }}
                      className={cn(
                        "flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm font-semibold transition hover:bg-muted/60",
                        profile.state === state
                          ? "bg-brand text-primary-foreground"
                          : "text-foreground",
                      )}
                    >
                      <span>{state}</span>
                      {profile.state === state ? (
                        <Check className="size-4 shrink-0" aria-hidden="true" />
                      ) : null}
                    </button>
                  ))
                ) : (
                  <p className="px-3 py-2 text-sm font-semibold text-muted-foreground">
                    No matching state. Choose Other state.
                  </p>
                )}
              </div>
            ) : null}
          </div>
        </Field>
        <Field label="District" icon={MapPin} error={errors.district}>
          <div className="relative">
            <input
              value={districtSearch}
              onChange={(event) => {
                const nextValue = event.target.value;
                setDistrictSearch(nextValue);
                setIsDistrictPickerOpen(Boolean(profile.state && districtOptions.length));
                if (!districtOptions.length) {
                  setProfile({ ...profile, district: nextValue }, "district");
                } else if (nextValue !== profile.district) {
                  setProfile({ ...profile, district: "" }, "district");
                }
              }}
              onFocus={() =>
                setIsDistrictPickerOpen(Boolean(profile.state && districtOptions.length))
              }
              onBlur={() => setIsDistrictPickerOpen(false)}
              placeholder={
                profile.state
                  ? districtOptions.length
                    ? "Search district"
                    : "Enter district"
                  : "Select state first"
              }
              disabled={!profile.state}
              role={districtOptions.length ? "combobox" : undefined}
              aria-expanded={districtOptions.length ? isDistrictPickerOpen : undefined}
              aria-controls={
                districtOptions.length ? "onboarding-district-options" : undefined
              }
              aria-invalid={Boolean(errors.district)}
              className={cn(
                "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand disabled:cursor-not-allowed disabled:opacity-60",
                errors.district ? "ring-destructive/70" : null,
              )}
            />
            {isDistrictPickerOpen ? (
              <div
                id="onboarding-district-options"
                role="listbox"
                className="absolute z-20 mt-2 max-h-64 w-full overflow-y-auto rounded-xl bg-background p-1 shadow-xl ring-1 ring-border/40"
              >
                {filteredDistricts.length ? (
                  [...filteredDistricts, "Other district"].map((district) => (
                    <button
                      key={district}
                      type="button"
                      role="option"
                      aria-selected={profile.district === district}
                      onMouseDown={(event) => event.preventDefault()}
                      onClick={() => {
                        setProfile({ ...profile, district }, "district");
                        setDistrictSearch(district);
                        setIsDistrictPickerOpen(false);
                      }}
                      className={cn(
                        "flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm font-semibold transition hover:bg-muted/60",
                        profile.district === district
                          ? "bg-brand text-primary-foreground"
                          : "text-foreground",
                      )}
                    >
                      <span>{district}</span>
                      {profile.district === district ? (
                        <Check className="size-4 shrink-0" aria-hidden="true" />
                      ) : null}
                    </button>
                  ))
                ) : (
                  <button
                    type="button"
                    role="option"
                    aria-selected={profile.district === "Other district"}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => {
                      setProfile({ ...profile, district: "Other district" }, "district");
                      setDistrictSearch("Other district");
                      setIsDistrictPickerOpen(false);
                    }}
                    className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm font-semibold transition hover:bg-muted/60"
                  >
                    Other district
                  </button>
                )}
              </div>
            ) : null}
          </div>
        </Field>
        <Field label="Age group" icon={Users} error={errors.ageGroup}>
          <select
            value={profile.ageGroup}
            onChange={(event) =>
              setProfile({ ...profile, ageGroup: event.target.value }, "ageGroup")
            }
            aria-invalid={Boolean(errors.ageGroup)}
            className={cn(
              "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand",
              errors.ageGroup ? "ring-destructive/70" : null,
            )}
          >
            <option value="">Select age group</option>
            {ageGroups.map((ageGroup) => (
              <option key={ageGroup} value={ageGroup}>
                {ageGroup}
              </option>
            ))}
          </select>
        </Field>
      </div>
    </StepFrame>
  );
}

function RoleStep({
  selectedUses,
  setSelectedUses,
  profile,
  setProfile,
  errors,
}: {
  selectedUses: UseChoiceId[];
  setSelectedUses: (uses: UseChoiceId[]) => void;
  profile: {
    username: string;
    state: string;
    district: string;
    ageGroup: string;
    profession: string;
  };
  setProfile: (
    profile: {
      username: string;
      state: string;
      district: string;
      ageGroup: string;
      profession: string;
    },
    clearKey?: OnboardingErrorKey,
  ) => void;
  errors: Partial<Record<OnboardingErrorKey, string>>;
}) {
  const maxSelections = 4;
  const shouldAskProfession = selectedUses.some((choice) =>
    professionalPromptChoices.includes(choice),
  );

  function toggleUseChoice(choiceId: UseChoiceId) {
    if (selectedUses.includes(choiceId)) {
      setSelectedUses(selectedUses.filter((id) => id !== choiceId));
      return;
    }

    if (selectedUses.length >= maxSelections) {
      return;
    }

    setSelectedUses([...selectedUses, choiceId]);
  }

  return (
    <StepFrame
      eyebrow="Your Croxz"
      title="How do you want to use Croxz?"
      copy="Choose what you want to do here. You can change this anytime."
    >
      <div className="max-w-6xl space-y-3">
        <SectionPanel
          title={`Select all that apply (${selectedUses.length}/${maxSelections})`}
        >
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {useChoices.map((choice) => {
              const Icon = choice.icon;
              const active = selectedUses.includes(choice.id);
              const disabled = !active && selectedUses.length >= maxSelections;
              const detailId = `use-choice-${choice.id}-detail`;

              return (
                <button
                  key={choice.id}
                  type="button"
                  onClick={() => toggleUseChoice(choice.id)}
                  disabled={disabled}
                  aria-describedby={detailId}
                  className={cn(
                    "group relative min-h-[104px] rounded-xl p-3 text-left ring-1 transition duration-300 focus-visible:z-30 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
                    active
                      ? "bg-brand text-primary-foreground ring-brand shadow-md shadow-brand/15"
                      : "bg-background/65 ring-border/25 hover:z-20 hover:-translate-y-0.5 hover:bg-muted/40",
                    disabled
                      ? "cursor-not-allowed opacity-45 hover:translate-y-0 hover:bg-background/65"
                      : null,
                  )}
                >
                  <span className="flex items-start gap-2.5">
                    <span
                      className={cn(
                        "flex size-7 shrink-0 items-center justify-center rounded-lg",
                        active ? "bg-primary-foreground/10 text-primary-foreground" : "bg-brand/10 text-brand",
                      )}
                    >
                      <Icon className="size-3.5" aria-hidden="true" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-[12px] font-semibold leading-4">{choice.label}</span>
                      <span
                        className={cn(
                          "mt-1 block text-[11px] leading-4",
                          active ? "opacity-80" : "text-muted-foreground",
                        )}
                      >
                        {choice.description}
                      </span>
                    </span>
                  </span>
                  <span
                    id={detailId}
                    className={cn(
                      "pointer-events-none absolute left-3 right-3 top-[calc(100%+0.5rem)] z-40 hidden rounded-xl border p-3 text-[11px] leading-5 shadow-xl backdrop-blur-md group-hover:block group-focus-visible:block",
                      active
                        ? "border-primary-foreground/20 bg-brand/95 text-primary-foreground"
                        : "border-border/50 bg-background/95 text-foreground",
                    )}
                  >
                    <span className="mb-1 block text-[10px] font-semibold uppercase tracking-[0.14em] opacity-70">
                      What this means
                    </span>
                    {choice.detail}
                  </span>
                </button>
              );
            })}
          </div>
          {errors.intent ? <InlineError>{errors.intent}</InlineError> : null}
        </SectionPanel>

        {shouldAskProfession ? (
          <SectionPanel title="What is your field?">
            <label className="flex flex-col gap-2">
              <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                <BriefcaseBusiness className="size-3.5 text-brand" aria-hidden="true" />
                Optional
              </span>
              <input
                value={profile.profession}
                onChange={(event) =>
                  setProfile({ ...profile, profession: event.target.value })
                }
                maxLength={120}
                placeholder="Journalist, civil engineer, lawyer, teacher, researcher..."
                className="h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 placeholder:text-muted-foreground/55 focus:ring-brand"
              />
              <span className="text-xs leading-5 text-muted-foreground">
                This is not verification. It helps Croxz understand the experience or
                knowledge you may bring.
              </span>
            </label>
          </SectionPanel>
        ) : null}
      </div>
    </StepFrame>
  );
}

function StepFrame({
  eyebrow,
  title,
  copy,
  children,
}: {
  eyebrow: string;
  title: string;
  copy: string;
  children: ReactNode;
}) {
  return (
    <div className="mx-auto w-full max-w-5xl space-y-8">
      <div className="mx-auto max-w-4xl text-center">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brand">{eyebrow}</p>
        <h1 className="mt-3 font-serif text-[clamp(1.75rem,3vw,3.15rem)] font-semibold leading-tight text-balance">
          {title}
        </h1>
        <p className="mx-auto mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">{copy}</p>
      </div>
      {children}
    </div>
  );
}

function Field({
  label,
  icon: Icon,
  children,
  error,
}: {
  label: string;
  icon: LucideIcon;
  children: ReactNode;
  error?: string;
}) {
  return (
    <label className="space-y-2">
      <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
        <Icon className="size-3.5 text-brand" aria-hidden="true" />
        {label}
      </span>
      {children}
      {error ? <InlineError>{error}</InlineError> : null}
    </label>
  );
}

function InlineError({ children }: { children: ReactNode }) {
  return (
    <span className="block text-xs font-semibold text-destructive" role="alert">
      {children}
    </span>
  );
}

function SectionPanel({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-2xl bg-card/58 p-3.5 ring-1 ring-border/20 backdrop-blur-sm dark:ring-white/8">
      <h2 className="mb-3 text-sm font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function IssueBackdrop() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      <div className="absolute left-1/2 top-[-18rem] h-[42rem] w-[70rem] -translate-x-1/2 rounded-full bg-brand/8 blur-3xl" />
      <div className="absolute inset-0 opacity-[0.055] [background-image:linear-gradient(to_right,currentColor_1px,transparent_1px),linear-gradient(to_bottom,currentColor_1px,transparent_1px)] [background-size:48px_48px]" />
      {backgroundWords.map((label, index) => (
        <span
          key={label}
          className="absolute rounded-full border border-brand/15 bg-brand/5 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-brand/38"
          style={{
            top: `${9 + ((index * 17) % 78)}%`,
            left: `${5 + ((index * 23) % 86)}%`,
            transform: `rotate(${index % 2 ? 6 : -7}deg)`,
          }}
        >
          {label}
        </span>
      ))}
    </div>
  );
}
