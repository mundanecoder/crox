"use client";

import { Show, SignInButton, useAuth, useUser } from "@clerk/nextjs";
import {
  ArrowRight,
  BriefcaseBusiness,
  Check,
  ChevronLeft,
  FileText,
  Languages,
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
import { cn } from "@/lib/utils";

type StepId = "about" | "interests" | "preferences";
type OnboardingErrorKey =
  | "username"
  | "state"
  | "district"
  | "ageGroup"
  | "languages"
  | "topics"
  | "intent"
  | "helpNote";

type IntentId =
  | "affected"
  | "evidence"
  | "lawyer"
  | "activist"
  | "expert"
  | "journalist"
  | "verifier"
  | "volunteer";

type Option = {
  id: string;
  label: string;
};

type IntentOption = {
  id: IntentId;
  label: string;
  description: string;
  icon: LucideIcon;
};

const steps: Array<{ id: StepId; label: string }> = [
  { id: "about", label: "About you" },
  { id: "interests", label: "Interests" },
  { id: "preferences", label: "Preferences" },
];

const states = [
  "Assam",
  "Bihar",
  "Delhi",
  "Karnataka",
  "Maharashtra",
  "Odisha",
  "Rajasthan",
  "Tamil Nadu",
  "Uttar Pradesh",
  "India-wide",
];

const ageGroups = ["Under 18", "18-24", "25-34", "35-44", "45-60", "60+"];

const languages = [
  "English",
  "Hindi",
  "Assamese",
  "Bengali",
  "Tamil",
  "Kannada",
  "Odia",
  "Marathi",
  "Telugu",
  "Malayalam",
];

const topics: Option[] = [
  { id: "education", label: "Education system" },
  { id: "waterlogging", label: "Waterlogging" },
  { id: "political-awareness", label: "Political awareness" },
  { id: "corruption", label: "Corruption" },
  { id: "public-funds", label: "Public funds" },
  { id: "healthcare", label: "Healthcare" },
  { id: "roads", label: "Roads and transport" },
  { id: "water", label: "Water supply" },
  { id: "floods", label: "Floods and relief" },
  { id: "jobs-exams", label: "Jobs and exams" },
  { id: "women-safety", label: "Women safety" },
  { id: "student-rights", label: "Student rights" },
  { id: "environment", label: "Environment" },
  { id: "local-governance", label: "Local governance" },
  { id: "public-safety", label: "Public safety" },
  { id: "digital-rights", label: "Digital rights" },
];

const intents: IntentOption[] = [
  {
    id: "affected",
    label: "Affected citizen",
    description: "I want help or want to share impact.",
    icon: Users,
  },
  {
    id: "evidence",
    label: "Evidence contributor",
    description: "I can add photos, documents, locations, or facts.",
    icon: FileText,
  },
  {
    id: "lawyer",
    label: "Lawyer",
    description: "I can help with legal direction.",
    icon: Scale,
  },
  {
    id: "activist",
    label: "Activist",
    description: "I can help organize lawful action.",
    icon: Megaphone,
  },
  {
    id: "expert",
    label: "Expert",
    description: "I can review topic-specific facts.",
    icon: Stethoscope,
  },
  {
    id: "journalist",
    label: "Journalist",
    description: "I follow public-interest stories.",
    icon: Newspaper,
  },
  {
    id: "verifier",
    label: "Local verifier",
    description: "I can check ground reality nearby.",
    icon: MapPin,
  },
  {
    id: "volunteer",
    label: "Volunteer",
    description: "I can help with notes, translation, or coordination.",
    icon: BriefcaseBusiness,
  },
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

function toggleValue(values: string[], value: string) {
  return values.includes(value)
    ? values.filter((item) => item !== value)
    : [...values, value];
}

export function CroxOnboarding() {
  const router = useRouter();
  const { getToken, isSignedIn } = useAuth();
  const { user } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading, refresh } = useCurrentCroxUser();
  const [stepIndex, setStepIndex] = useState(0);
  const [showCommitment, setShowCommitment] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [hasCompletedThisSession, setHasCompletedThisSession] = useState(false);
  const [selectedTopics, setSelectedTopics] = useState<string[]>([]);
  const [selectedLanguages, setSelectedLanguages] = useState<string[]>([]);
  const [selectedIntent, setSelectedIntent] = useState<IntentId | "">("");
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<OnboardingErrorKey, string>>
  >({});
  const [profile, setProfile] = useState({
    username: user?.username ?? "",
    state: "",
    district: "",
    ageGroup: "",
    helpNote: "",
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
      router.replace("/feed");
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
    const helpNote = profile.helpNote.trim();

    if (step === "about") {
      return {
        ...(username.length < 2
          ? { username: "Enter a public username with at least 2 characters." }
          : {}),
        ...(!profile.state ? { state: "Choose your state or public scope." } : {}),
        ...(district.length < 2
          ? { district: "Enter your city or district." }
          : {}),
        ...(!profile.ageGroup ? { ageGroup: "Choose your age group." } : {}),
        ...(selectedLanguages.length === 0
          ? { languages: "Choose at least one language." }
          : {}),
      };
    }

    if (step === "interests") {
      return selectedTopics.length === 0
        ? { topics: "Choose at least one issue topic." }
        : {};
    }

    return {
      ...(!selectedIntent ? { intent: "Choose how you want to participate." } : {}),
      ...(helpNote.length < 10
        ? { helpNote: "Write at least 10 characters about how you can help." }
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
    if (showCommitment) {
      setShowCommitment(false);
      return;
    }

    setStepIndex((value) => Math.max(value - 1, 0));
  }

  function toggleTopic(topicId: string) {
    const isSelected = selectedTopics.includes(topicId);

    if (!isSelected && selectedTopics.length >= 5) {
      return;
    }

    setSelectedTopics(toggleValue(selectedTopics, topicId));
    setFieldErrors((errors) => ({ ...errors, topics: undefined }));
    setSaveError(null);
  }

  async function completeOnboarding() {
    setSaveError(null);

    const username = profile.username.trim();
    const district = profile.district.trim();
    const helpNote = profile.helpNote.trim();

    const allErrors = steps.reduce<Partial<Record<OnboardingErrorKey, string>>>(
      (errors, step) => ({ ...errors, ...getStepErrors(step.id) }),
      {},
    );
    const firstInvalidStep = getFirstInvalidStep();

    if (firstInvalidStep >= 0) {
      setFieldErrors(allErrors);
      setStepIndex(firstInvalidStep);
      setShowCommitment(false);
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
          preferred_languages: selectedLanguages,
          interest_topics: selectedTopics,
          participation_intent: selectedIntent,
          help_note: helpNote,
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
              {!showCommitment ? (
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
              ) : null}

              <div className="flex min-h-[620px] flex-col justify-between rounded-[1.4rem] bg-background/52 p-5 backdrop-blur-xl sm:p-7 lg:p-10">
                {showCommitment ? (
                  <CommitmentStep
                    displayName={displayName}
                    error={saveError}
                    isSaving={isSaving}
                    onConfirm={completeOnboarding}
                  />
                ) : (
                  <>
                    {activeStep.id === "about" ? (
                      <AboutStep
                        displayName={displayName}
                        profile={profile}
                        setProfile={setFieldValue}
                        selectedLanguages={selectedLanguages}
                        setSelectedLanguages={(languages) => {
                          setSelectedLanguages(languages);
                          setFieldErrors((errors) => ({
                            ...errors,
                            languages: undefined,
                          }));
                          setSaveError(null);
                        }}
                        errors={fieldErrors}
                      />
                    ) : activeStep.id === "interests" ? (
                      <InterestsStep
                        selectedTopics={selectedTopics}
                        toggleTopic={toggleTopic}
                        error={fieldErrors.topics}
                      />
                    ) : (
                      <PreferencesStep
                        selectedIntent={selectedIntent}
                        setSelectedIntent={(intent) => {
                          setSelectedIntent(intent);
                          setFieldErrors((errors) => ({ ...errors, intent: undefined }));
                          setSaveError(null);
                        }}
                        profile={profile}
                        setProfile={setFieldValue}
                        errors={fieldErrors}
                      />
                    )}
                  </>
                )}

                <div className="mt-10 flex flex-col gap-3 border-t border-border/20 pt-5 sm:flex-row sm:items-center sm:justify-between dark:border-white/8">
                  {!showCommitment && saveError ? (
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
                    {showCommitment ? null : activeStep.id === "preferences" ? (
                      <Button
                        type="button"
                        disabled={Object.keys(getStepErrors(activeStep.id)).length > 0}
                        onClick={() => {
                          if (validateStep(activeStep.id)) {
                            setShowCommitment(true);
                          }
                        }}
                        className="bg-brand text-primary-foreground shadow-brand/15 hover:bg-brand/90"
                      >
                        Continue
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
    <div className="grid grid-cols-3 overflow-hidden rounded-2xl bg-background/42 p-1 ring-1 ring-border/20 dark:ring-white/8">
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

function CommitmentStep({
  displayName,
  error,
  isSaving,
  onConfirm,
}: {
  displayName: string;
  error: string | null;
  isSaving: boolean;
  onConfirm: () => void;
}) {
  return (
    <div className="flex min-h-[500px] flex-col items-center justify-center text-center">
      <div className="max-w-3xl space-y-6">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brand">
          Before you enter
        </p>
        <h1 className="font-serif text-[clamp(2rem,4.6vw,4.4rem)] font-semibold leading-[0.96] text-balance">
          Hey {displayName}, this starts with you.
        </h1>
        <p className="mx-auto max-w-2xl text-sm leading-6 text-muted-foreground">
          You are not here because you wanted another app. You are here because your
          surroundings, your people, and your neighbourhood need better choices. Let us
          start with ourselves, then work together until public problems cannot be ignored.
        </p>

        <Button
          type="button"
          size="lg"
          disabled={isSaving}
          onClick={onConfirm}
          className="bg-brand text-primary-foreground shadow-brand/15 hover:bg-brand/90"
        >
          {isSaving ? "Saving" : "I am in it"}
          <ArrowRight className="size-4" aria-hidden="true" />
        </Button>
        {error ? (
          <p
            className="text-sm font-semibold text-destructive"
            role="alert"
            aria-live="polite"
          >
            {error}
          </p>
        ) : null}
      </div>
    </div>
  );
}

function AboutStep({
  displayName,
  profile,
  setProfile,
  selectedLanguages,
  setSelectedLanguages,
  errors,
}: {
  displayName: string;
  profile: {
    username: string;
    state: string;
    district: string;
    ageGroup: string;
    helpNote: string;
  };
  setProfile: (
    profile: {
      username: string;
      state: string;
      district: string;
      ageGroup: string;
      helpNote: string;
    },
    clearKey?: OnboardingErrorKey,
  ) => void;
  selectedLanguages: string[];
  setSelectedLanguages: (languages: string[]) => void;
  errors: Partial<Record<OnboardingErrorKey, string>>;
}) {
  return (
    <StepFrame
      eyebrow="About you"
      title={`Hi ${displayName}, welcome to the journey.`}
      copy="Croxz uses this to personalize your feed. No full address, ID, or document is needed here."
    >
      <div className="grid max-w-5xl gap-4 md:grid-cols-2 xl:grid-cols-4">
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
        <Field label="State or scope" icon={MapPin} error={errors.state}>
          <select
            value={profile.state}
            onChange={(event) =>
              setProfile({ ...profile, state: event.target.value }, "state")
            }
            aria-invalid={Boolean(errors.state)}
            className={cn(
              "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand",
              errors.state ? "ring-destructive/70" : null,
            )}
          >
            <option value="">Select state or scope</option>
            {states.map((state) => (
              <option key={state} value={state}>
                {state}
              </option>
            ))}
          </select>
        </Field>
        <Field label="District or city" icon={MapPin} error={errors.district}>
          <input
            value={profile.district}
            onChange={(event) =>
              setProfile({ ...profile, district: event.target.value }, "district")
            }
            placeholder="Your city or district"
            aria-invalid={Boolean(errors.district)}
            className={cn(
              "h-12 w-full rounded-xl bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/40 focus:ring-brand",
              errors.district ? "ring-destructive/70" : null,
            )}
          />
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

      <div className="max-w-4xl space-y-3">
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
          <Languages className="size-3.5 text-brand" aria-hidden="true" />
          Preferred languages
        </p>
        <div className="flex flex-wrap gap-2">
          {languages.map((language) => (
            <ChoiceButton
              key={language}
              active={selectedLanguages.includes(language)}
              onClick={() => setSelectedLanguages(toggleValue(selectedLanguages, language))}
              compact
            >
              {language}
            </ChoiceButton>
          ))}
        </div>
        {errors.languages ? <InlineError>{errors.languages}</InlineError> : null}
      </div>

    </StepFrame>
  );
}

function InterestsStep({
  selectedTopics,
  toggleTopic,
  error,
}: {
  selectedTopics: string[];
  toggleTopic: (topicId: string) => void;
  error?: string;
}) {
  return (
    <StepFrame
      eyebrow="Interests"
      title="Choose 5 issues that matter to you."
      copy="These choices shape your first feed, rooms, discussions, and alerts."
    >
      <div className="space-y-3">
        <div className="flex items-center justify-between text-xs font-semibold text-muted-foreground">
          <span>Pick up to 5</span>
          <span className={cn(selectedTopics.length >= 5 ? "text-brand" : null)}>
            {selectedTopics.length}/5 selected
          </span>
        </div>
        <div className="flex max-w-6xl flex-wrap gap-2">
          {topics.map((topic) => {
            const active = selectedTopics.includes(topic.id);
            const disabled = !active && selectedTopics.length >= 5;

            return (
              <ChoiceButton
                key={topic.id}
                active={active}
                disabled={disabled}
                onClick={() => toggleTopic(topic.id)}
              >
                {topic.label}
              </ChoiceButton>
            );
          })}
        </div>
        {error ? <InlineError>{error}</InlineError> : null}
      </div>
    </StepFrame>
  );
}

function PreferencesStep({
  selectedIntent,
  setSelectedIntent,
  profile,
  setProfile,
  errors,
}: {
  selectedIntent: IntentId | "";
  setSelectedIntent: (intent: IntentId) => void;
  profile: {
    username: string;
    state: string;
    district: string;
    ageGroup: string;
    helpNote: string;
  };
  setProfile: (
    profile: {
      username: string;
      state: string;
      district: string;
      ageGroup: string;
      helpNote: string;
    },
    clearKey?: OnboardingErrorKey,
  ) => void;
  errors: Partial<Record<OnboardingErrorKey, string>>;
}) {
  return (
    <StepFrame
      eyebrow="Preferences"
      title="How should Croxz route useful work to you?"
      copy="Tell Croxz how you want to participate and write a short note about how you could help."
    >
      <div className="max-w-6xl space-y-3">
        <SectionPanel title="How can you participate?">
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {intents.map((intent) => {
              const Icon = intent.icon;
              const active = selectedIntent === intent.id;

              return (
                <button
                  key={intent.id}
                  type="button"
                  onClick={() => setSelectedIntent(intent.id)}
                  className={cn(
                    "rounded-xl p-2.5 text-left ring-1 transition duration-300",
                    active
                      ? "bg-brand text-primary-foreground ring-brand shadow-md shadow-brand/15"
                      : "bg-background/65 ring-border/25 hover:-translate-y-0.5 hover:bg-muted/40",
                  )}
                >
                  <span className="flex items-center gap-2.5">
                    <span
                      className={cn(
                        "flex size-7 shrink-0 items-center justify-center rounded-lg",
                        active ? "bg-primary-foreground/10 text-primary-foreground" : "bg-brand/10 text-brand",
                      )}
                    >
                      <Icon className="size-3.5" aria-hidden="true" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-[12px] font-semibold">{intent.label}</span>
                      <span className={cn("mt-0.5 block truncate text-[11px]", active ? "opacity-80" : "text-muted-foreground")}>
                        {intent.description}
                      </span>
                    </span>
                  </span>
                </button>
              );
            })}
          </div>
          {errors.intent ? <InlineError>{errors.intent}</InlineError> : null}
        </SectionPanel>

        <SectionPanel title="How could you help?">
          <label className="flex h-full flex-col gap-2">
            <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
              <FileText className="size-3.5 text-brand" aria-hidden="true" />
              Short note
            </span>
            <textarea
              value={profile.helpNote}
              onChange={(event) =>
                setProfile({ ...profile, helpNote: event.target.value }, "helpNote")
              }
              rows={8}
              maxLength={420}
              placeholder="Describe the issues you can report or verify."
              aria-invalid={Boolean(errors.helpNote)}
              className={cn(
                "min-h-32 resize-none rounded-xl bg-background px-4 py-3 text-sm font-medium leading-6 outline-none ring-1 ring-border/40 placeholder:text-muted-foreground/55 focus:ring-brand",
                errors.helpNote ? "ring-destructive/70" : null,
              )}
            />
            <span className="flex items-center justify-between gap-3 text-xs text-muted-foreground">
              {errors.helpNote ? <InlineError>{errors.helpNote}</InlineError> : <span />}
              <span>{profile.helpNote.length}/420</span>
            </span>
          </label>
        </SectionPanel>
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
    <div className="space-y-8">
      <div className="max-w-4xl">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-brand">{eyebrow}</p>
        <h1 className="mt-3 font-serif text-[clamp(1.75rem,3vw,3.15rem)] font-semibold leading-tight text-balance">
          {title}
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-muted-foreground">{copy}</p>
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

function ChoiceButton({
  active,
  onClick,
  compact,
  disabled,
  children,
}: {
  active: boolean;
  onClick: () => void;
  compact?: boolean;
  disabled?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "inline-flex items-center justify-between rounded-full text-left text-[13px] font-semibold ring-1 transition duration-300",
        compact ? "px-3 py-2" : "min-h-0 px-3.5 py-2.5",
        active
          ? "bg-brand text-primary-foreground ring-brand shadow-sm shadow-brand/15"
          : "bg-background/62 text-foreground ring-border/25 hover:bg-muted/45",
        disabled ? "cursor-not-allowed opacity-35 hover:translate-y-0 hover:bg-background/62" : null,
      )}
    >
      <span>{children}</span>
      {active ? <Check className="ml-3 size-4 shrink-0" aria-hidden="true" /> : null}
    </button>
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
