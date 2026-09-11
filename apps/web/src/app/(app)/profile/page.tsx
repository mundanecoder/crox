"use client";

import { useAuth, useUser } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { UserAvatar } from "@/components/app/user-avatar";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  listMyIssueRequests,
  type IssueRequest,
  type IssueRequestStatus,
} from "@/lib/crox-issue-requests";
import { listIssues, type Issue } from "@/lib/crox-issues";
import {
  getMyParticipationSummary,
  type ParticipationSummary,
} from "@/lib/crox-participation";
import { croxPublicDisplayName } from "@/lib/crox-permissions";
import { cn } from "@/lib/utils";

type ProfileTab = "activity" | "credits";

const statusMeta = {
  submitted: {
    label: "Under review",
    icon: "material-symbols:hourglass-top-rounded",
    className: "bg-muted text-muted-foreground ring-border/25",
  },
  approved: {
    label: "Approved",
    icon: "material-symbols:check-circle-rounded",
    className: "bg-brand/10 text-brand ring-brand/20",
  },
  rejected: {
    label: "Rejected",
    icon: "material-symbols:cancel-rounded",
    className: "bg-destructive/10 text-destructive ring-destructive/20",
  },
  duplicate_redirected: {
    label: "Redirected",
    icon: "material-symbols:call-merge-rounded",
    className: "bg-sky-500/10 text-sky-700 ring-sky-500/20 dark:text-sky-300",
  },
} satisfies Record<
  IssueRequestStatus,
  { label: string; icon: string; className: string }
>;

export default function ProfilePage() {
  const { getToken } = useAuth();
  const { user: clerkUser, isLoaded: isClerkLoaded } = useUser();
  const { user: croxUser, isLoading: isCroxUserLoading } = useCurrentCroxUser();
  const [issueRequests, setIssueRequests] = useState<IssueRequest[]>([]);
  const [publishedIssues, setPublishedIssues] = useState<Issue[]>([]);
  const [isActivityLoading, setIsActivityLoading] = useState(true);
  const [activityError, setActivityError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<ProfileTab>("activity");
  const [participationSummary, setParticipationSummary] =
    useState<ParticipationSummary | null>(null);
  const [isCreditsLoading, setIsCreditsLoading] = useState(true);
  const [creditsError, setCreditsError] = useState<string | null>(null);
  const isLoading = !isClerkLoaded || isCroxUserLoading;
  const displayName = croxPublicDisplayName(
    croxUser,
    clerkUser?.fullName ?? clerkUser?.firstName ?? "Croxz user",
  );
  const username = croxUser?.username ? `@${croxUser.username}` : null;
  const shouldShowHandleUnderName = Boolean(
    username && displayName.toLowerCase() !== username.replace("@", "").toLowerCase(),
  );
  const email =
    croxUser?.show_email_on_profile
      ? clerkUser?.primaryEmailAddress?.emailAddress ?? croxUser.email ?? ""
      : "";
  const location =
    croxUser?.show_location_on_profile
      ? [croxUser.district, croxUser.state].filter(Boolean).join(", ")
      : "";
  const joinedAt = clerkUser?.createdAt
    ? new Intl.DateTimeFormat("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      }).format(clerkUser.createdAt)
    : "New member";

  const issueByRequestId = useMemo(() => {
    return new Map(
      publishedIssues
        .filter((issue) => issue.source_issue_request_id)
        .map((issue) => [issue.source_issue_request_id, issue]),
    );
  }, [publishedIssues]);

  const requestCounts = useMemo(() => {
    return issueRequests.reduce(
      (current, request) => {
        current[getProfileRequestStatus(request, issueByRequestId.get(request.id))] += 1;
        return current;
      },
      {
        submitted: 0,
        approved: 0,
        rejected: 0,
        duplicate_redirected: 0,
      } satisfies Record<IssueRequestStatus, number>,
    );
  }, [issueByRequestId, issueRequests]);

  async function loadProfileActivity({
    showLoading = true,
  }: { showLoading?: boolean } = {}) {
    if (showLoading) setIsActivityLoading(true);
    setActivityError(null);

    try {
      const [myRequests, issues] = await Promise.all([
        listMyIssueRequests(getToken),
        listIssues(getToken),
      ]);
      setIssueRequests(myRequests);
      setPublishedIssues(issues);
    } catch (error) {
      setActivityError(
        error instanceof Error
          ? error.message
          : "Could not load your profile activity.",
      );
    } finally {
      setIsActivityLoading(false);
    }
  }

  async function loadCredits({ showLoading = true }: { showLoading?: boolean } = {}) {
    if (showLoading) setIsCreditsLoading(true);
    setCreditsError(null);

    try {
      setParticipationSummary(await getMyParticipationSummary(getToken));
    } catch (error) {
      setCreditsError(
        error instanceof Error ? error.message : "Your credits could not be loaded.",
      );
    } finally {
      setIsCreditsLoading(false);
    }
  }

  useEffect(() => {
    if (isLoading) return;

    const timeoutId = window.setTimeout(() => {
      void loadProfileActivity({ showLoading: true });
      void loadCredits({ showLoading: true });
    }, 0);

    return () => window.clearTimeout(timeoutId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading]);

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
              {shouldShowHandleUnderName ? (
                <p className="truncate text-sm font-semibold text-muted-foreground">
                  {username}
                </p>
              ) : null}
            </div>
          </div>
          <Button variant="secondary" asChild>
            <Link href="/settings">Edit profile</Link>
          </Button>
        </div>

        <div className="mt-4">
          <ProfileFact
            icon="material-symbols:event-rounded"
            label="Joined"
            value={joinedAt}
          />
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          <ProfileFact
            icon="material-symbols:group-rounded"
            label="Followers"
            value={String(croxUser?.follower_count ?? 0)}
          />
          <ProfileFact
            icon="material-symbols:person-add-rounded"
            label="Following"
            value={String(croxUser?.following_count ?? 0)}
          />
        </div>

        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {username ? (
            <ProfileFact
              icon="material-symbols:alternate-email-rounded"
              label="Username"
              value={username}
            />
          ) : null}
          {email ? (
            <ProfileFact
              icon="material-symbols:mail-rounded"
              label="Email"
              value={email}
            />
          ) : null}
          {location ? (
            <ProfileFact
              icon="material-symbols:location-on-rounded"
              label="Location"
              value={location}
            />
          ) : null}
          {croxUser?.show_languages_on_profile && croxUser.preferred_languages.length ? (
            <ProfileFact
              icon="material-symbols:translate-rounded"
              label="Languages"
              value={croxUser.preferred_languages.join(", ")}
            />
          ) : null}
          {croxUser?.show_topics_on_profile && croxUser.interest_topics.length ? (
            <ProfileFact
              icon="material-symbols:interests-rounded"
              label="Focus areas"
              value={croxUser.interest_topics.join(", ")}
            />
          ) : null}
          {croxUser?.show_participation_intent_on_profile &&
          croxUser.participation_intent ? (
            <ProfileFact
              icon="material-symbols:volunteer-activism-rounded"
              label="Participation"
              value={croxUser.participation_intent}
            />
          ) : null}
        </div>

        {croxUser?.show_help_note_on_profile && croxUser.help_note ? (
          <div className="mt-3 rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-xs font-semibold text-muted-foreground">Help note</p>
            <p className="mt-1 text-sm font-semibold leading-6">{croxUser.help_note}</p>
          </div>
        ) : null}
      </header>

      <section
        role="tablist"
        aria-label="Profile details"
        className="grid grid-cols-3 border-b border-border/35 text-center text-sm font-bold dark:border-white/8"
      >
        <ProfileTabButton
          id="profile-activity-tab"
          controls="profile-activity-panel"
          isActive={activeTab === "activity"}
          onClick={() => setActiveTab("activity")}
        >
          Activity
        </ProfileTabButton>
        <button
          type="button"
          role="tab"
          aria-selected="false"
          disabled
          title="Evidence activity is coming soon"
          className="cursor-not-allowed px-4 py-3 text-muted-foreground/55"
        >
          Evidence
        </button>
        <ProfileTabButton
          id="profile-credits-tab"
          controls="profile-credits-panel"
          isActive={activeTab === "credits"}
          onClick={() => setActiveTab("credits")}
        >
          Credits
        </ProfileTabButton>
      </section>

      {activeTab === "activity" ? (
      <section
        id="profile-activity-panel"
        role="tabpanel"
        aria-labelledby="profile-activity-tab"
        className="space-y-4 px-4 py-5 pb-24"
      >
        <div className="grid gap-2 sm:grid-cols-3">
          <ProfileFact
            icon="material-symbols:hourglass-top-rounded"
            label="Under review"
            value={String(requestCounts.submitted)}
          />
          <ProfileFact
            icon="material-symbols:check-circle-rounded"
            label="Approved"
            value={String(requestCounts.approved)}
          />
          <ProfileFact
            icon="material-symbols:cancel-rounded"
            label="Rejected"
            value={String(requestCounts.rejected)}
          />
        </div>

        <div className="rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/20 px-4 py-3 dark:border-white/8">
            <div>
              <h2 className="text-sm font-semibold">My issue requests</h2>
              <p className="mt-1 text-xs text-muted-foreground">
                Track what you submitted and open moderator decisions.
              </p>
            </div>
            <Button size="sm" className="bg-brand text-primary-foreground hover:bg-brand/90" asChild>
              <Link href="/request-issue">
                <Icon icon="material-symbols:add-rounded" className="size-4" aria-hidden="true" />
                Request issue
              </Link>
            </Button>
          </div>

          {activityError ? (
            <div className="flex flex-wrap items-center justify-between gap-3 p-4">
              <p className="text-sm font-semibold text-destructive">{activityError}</p>
              <Button
                type="button"
                size="sm"
                variant="secondary"
                onClick={() => void loadProfileActivity()}
              >
                Retry
              </Button>
            </div>
          ) : null}

          {isActivityLoading ? (
            <div className="space-y-1 p-3">
              {Array.from({ length: 3 }).map((_, index) => (
                <Skeleton key={index} className="h-24 rounded-lg" />
              ))}
            </div>
          ) : null}

          {!isActivityLoading && !activityError && issueRequests.length === 0 ? (
            <div className="flex items-start gap-3 p-4">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-brand/10 text-brand">
                <Icon icon="material-symbols:add-location-alt-rounded" className="size-4" aria-hidden="true" />
              </span>
              <div>
                <h3 className="text-sm font-semibold">No issue requests yet.</h3>
                <p className="mt-1 text-sm leading-6 text-muted-foreground">
                  Start one with a title, place, map pin, and evidence note.
                </p>
              </div>
            </div>
          ) : null}

          {!isActivityLoading && issueRequests.length > 0 ? (
            <div className="divide-y divide-border/20 dark:divide-white/8">
              {issueRequests.map((request) => (
                <ProfileIssueRequestRow
                  key={request.id}
                  request={request}
                  publishedIssue={issueByRequestId.get(request.id)}
                />
              ))}
            </div>
          ) : null}
        </div>
      </section>
      ) : (
        <CreditsPanel
          summary={participationSummary}
          isLoading={isCreditsLoading}
          error={creditsError}
          onRetry={() => void loadCredits()}
        />
      )}
    </>
  );
}

function ProfileTabButton({
  id,
  controls,
  isActive,
  onClick,
  children,
}: {
  id: string;
  controls: string;
  isActive: boolean;
  onClick: () => void;
  children: string;
}) {
  return (
    <button
      id={id}
      type="button"
      role="tab"
      aria-selected={isActive}
      aria-controls={controls}
      className={cn(
        "border-b-2 px-4 py-3 transition-colors",
        isActive
          ? "border-brand text-brand"
          : "border-transparent text-muted-foreground hover:text-foreground",
      )}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function CreditsPanel({
  summary,
  isLoading,
  error,
  onRetry,
}: {
  summary: ParticipationSummary | null;
  isLoading: boolean;
  error: string | null;
  onRetry: () => void;
}) {
  const allowance = summary?.allowances.find(({ category }) => category === "comment");

  return (
    <section
      id="profile-credits-panel"
      role="tabpanel"
      aria-labelledby="profile-credits-tab"
      className="space-y-4 px-4 py-5 pb-24"
    >
      <div>
        <h2 className="font-serif text-xl font-semibold">Comment credits</h2>
        <p className="mt-1 text-sm leading-6 text-muted-foreground">
          Each successful comment uses one credit. Your balance replenishes continuously.
        </p>
      </div>

      {isLoading ? <CreditsSkeleton /> : null}

      {!isLoading && error ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-destructive/5 p-4 ring-1 ring-destructive/20">
          <div>
            <p className="text-sm font-semibold text-destructive">Could not load credits</p>
            <p className="mt-1 text-sm text-muted-foreground">{error}</p>
          </div>
          <Button type="button" size="sm" variant="secondary" onClick={onRetry}>
            Retry
          </Button>
        </div>
      ) : null}

      {!isLoading && !error && summary && allowance ? (
        <CreditAllowanceCard summary={summary} allowance={allowance} />
      ) : null}

      {!isLoading && !error && !allowance ? (
        <div className="rounded-xl bg-muted/18 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
          No comment allowance is available for this account yet.
        </div>
      ) : null}
    </section>
  );
}

function CreditAllowanceCard({
  summary,
  allowance,
}: {
  summary: ParticipationSummary;
  allowance: ParticipationSummary["allowances"][number];
}) {
  const creditUnit = allowance.action_cost_units || 1;
  const capacity = allowance.base_capacity_units / creditUnit;
  const available = Math.min(capacity, Math.max(0, allowance.available_credits));
  const currentDeficit = Math.max(0, capacity - available);
  const availablePercent = capacity > 0 ? (available / capacity) * 100 : 0;

  return (
    <div className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-muted-foreground">Available now</p>
          <p className="mt-1 font-serif text-4xl font-semibold">
            {formatCredits(available)}
            <span className="ml-2 font-sans text-sm font-bold text-muted-foreground">
              of {formatCredits(capacity)} credits
            </span>
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-brand/10 px-3 py-1.5 text-xs font-bold text-brand ring-1 ring-brand/15">
          <Icon icon="material-symbols:shield-person-rounded" className="size-4" aria-hidden="true" />
          {trustLevelLabel(summary.trust_level)} allowance
        </span>
      </div>

      <div
        role="progressbar"
        aria-label="Comment credits available"
        aria-valuemin={0}
        aria-valuemax={capacity}
        aria-valuenow={available}
        className="mt-4 h-2 overflow-hidden rounded-full bg-background ring-1 ring-border/20"
      >
        <div
          className="h-full rounded-full bg-brand transition-[width]"
          style={{ width: `${availablePercent}%` }}
        />
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        <CreditMetric label="Credits left" value={formatCredits(available)} />
        <CreditMetric label="Current deficit" value={formatCredits(currentDeficit)} />
        <CreditMetric label="Capacity" value={formatCredits(capacity)} />
      </div>

      <div className="mt-4 flex items-start gap-3 rounded-lg bg-background/65 p-3 ring-1 ring-border/20 dark:ring-white/8">
        <Icon icon="material-symbols:autorenew-rounded" className="mt-0.5 size-5 shrink-0 text-brand" aria-hidden="true" />
        <p className="text-sm leading-6 text-muted-foreground">
          The current deficit is capacity minus your live balance, not total credits used today.
          Credits refill over 24 hours, up to your capacity.
          {allowance.mode === "observe"
            ? " During the current observation period, a zero balance does not block comments."
            : ""}
        </p>
      </div>
    </div>
  );
}

function CreditMetric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-background/65 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-xl font-black">{value}</p>
      <p className="mt-1 text-xs font-semibold text-muted-foreground">{label}</p>
    </div>
  );
}

function CreditsSkeleton() {
  return (
    <div className="rounded-xl bg-muted/18 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-2">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-10 w-48" />
        </div>
        <Skeleton className="h-7 w-32 rounded-full" />
      </div>
      <Skeleton className="mt-4 h-2 w-full rounded-full" />
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        {Array.from({ length: 3 }).map((_, index) => (
          <Skeleton key={index} className="h-16 rounded-lg" />
        ))}
      </div>
    </div>
  );
}

function formatCredits(value: number) {
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 }).format(value);
}

function trustLevelLabel(level: ParticipationSummary["trust_level"]) {
  return `${level.charAt(0).toUpperCase()}${level.slice(1)}`;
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

function ProfileIssueRequestRow({
  request,
  publishedIssue,
}: {
  request: IssueRequest;
  publishedIssue?: Issue;
}) {
  const status = getProfileRequestStatus(request, publishedIssue);
  const meta = statusMeta[status];

  return (
    <article className="p-4 transition hover:bg-muted/20">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={cn(
                "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-black ring-1",
                meta.className,
              )}
            >
              <Icon icon={meta.icon} className="size-3.5" aria-hidden="true" />
              {meta.label}
            </span>
            <span className="text-xs font-semibold text-muted-foreground">
              {request.topic} · {request.scope}
            </span>
          </div>
          <h3 className="mt-2 truncate text-sm font-black">{request.title}</h3>
          <p className="mt-1 line-clamp-2 text-sm leading-6 text-muted-foreground">
            {request.description}
          </p>
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs font-semibold text-muted-foreground">
            <span className="inline-flex items-center gap-1.5">
              <Icon icon="material-symbols:location-on-rounded" className="size-3.5 text-brand" aria-hidden="true" />
              {request.location}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Icon icon="material-symbols:schedule-rounded" className="size-3.5 text-brand" aria-hidden="true" />
              {formatDate(request.created_at)}
            </span>
            {request.pending_update_created_at ? (
              <span className="inline-flex items-center gap-1.5 text-amber-700 dark:text-amber-300">
                <Icon icon="material-symbols:edit-note-rounded" className="size-3.5" aria-hidden="true" />
                Pending edit
              </span>
            ) : null}
          </div>
          {request.review_reason ? (
            <p className="mt-2 rounded-lg bg-background/60 px-3 py-2 text-xs font-medium leading-5 text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              Decision reason: {request.review_reason}
            </p>
          ) : null}
        </div>

        <div className="flex shrink-0 flex-wrap gap-2">
          <Button size="sm" variant="secondary" asChild>
            <Link href={`/requests/${request.id}`}>View request</Link>
          </Button>
          {publishedIssue ? (
            <Button
              size="sm"
              className="bg-brand text-primary-foreground hover:bg-brand/90"
              asChild
            >
              <Link href={`/issues/${publishedIssue.slug}`}>Open room</Link>
            </Button>
          ) : null}
        </div>
      </div>
    </article>
  );
}

function getProfileRequestStatus(
  request: IssueRequest,
  publishedIssue?: Issue,
): IssueRequestStatus {
  if (request.status === "duplicate_redirected") return "duplicate_redirected";
  if (request.status === "rejected") return "rejected";
  if (request.status === "approved" || publishedIssue) return "approved";
  return "submitted";
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}
