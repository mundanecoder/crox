import {
  BadgeCheck,
  CalendarDays,
  FileText,
  Languages,
  MapPin,
  MessageCircle,
  Mail,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { notFound } from "next/navigation";
import type { ReactNode } from "react";

import { IssueCard } from "@/components/app/issue-card";
import { ProfileFollowButton } from "@/components/app/profile-follow-button";
import { UserAvatar } from "@/components/app/user-avatar";
import { getPublicUserProfile } from "@/lib/crox-users";
import { issueToRoom, listPublicIssues } from "@/lib/crox-issues";

export default async function PublicProfilePage({
  params,
}: {
  params: Promise<{ handle: string }>;
}) {
  const { handle } = await params;
  const profile = await getPublicUserProfile(handle);

  if (!profile) notFound();

  const isPrivate = profile.profile_visibility === "private";
  const issues = isPrivate ? [] : await listPublicIssues();
  const createdRooms = issues
    .filter((issue) => issue.creator_user_id === profile.id)
    .map(issueToRoom);
  const location = [profile.district, profile.state].filter(Boolean).join(", ");
  const shouldShowHandleUnderName =
    profile.display_name.toLowerCase() !== profile.handle.toLowerCase();

  return (
    <article>
      <header className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="h-24 rounded-2xl bg-[radial-gradient(circle_at_24%_20%,color-mix(in_oklch,var(--brand)_24%,transparent),transparent_36%),linear-gradient(135deg,color-mix(in_oklch,var(--brand)_13%,transparent),transparent)] ring-1 ring-border/25 dark:ring-white/8" />

        <div className="-mt-8 flex items-end justify-between gap-4 px-2">
          <div className="min-w-0">
            <UserAvatar
              imageUrl={profile.avatar_url}
              name={profile.display_name}
              size="lg"
              className="shadow-xl shadow-brand/20 ring-4 ring-background"
            />
            <div className="mt-4 min-w-0">
              <div className="flex min-w-0 items-center gap-2">
                <h1 className="truncate font-serif text-2xl font-semibold sm:text-3xl">
                  {profile.display_name}
                </h1>
                <BadgeCheck className="size-5 shrink-0 text-brand" aria-hidden="true" />
              </div>
              {shouldShowHandleUnderName ? (
                <p className="text-xs font-semibold text-muted-foreground">
                  @{profile.handle}
                </p>
              ) : null}
            </div>
          </div>

          <div className="flex shrink-0 flex-col items-end gap-3">
            {!isPrivate ? (
              <ProfileFollowButton
                handle={profile.handle}
                profileUserId={profile.id}
                initialFollowerCount={profile.follower_count}
              />
            ) : null}
            <div className="hidden rounded-xl bg-muted/20 px-4 py-3 text-right ring-1 ring-border/20 sm:block dark:ring-white/8">
              <p className="text-xl font-black">
                {profile.issue_count + profile.comment_count}
              </p>
              <p className="text-[11px] font-bold text-muted-foreground">
                public signals
              </p>
            </div>
          </div>
        </div>

        {profile.help_note && !isPrivate ? (
          <p className="mt-4 px-2 text-sm leading-6 text-muted-foreground">
            {profile.help_note}
          </p>
        ) : null}

        <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 px-2 text-xs font-semibold text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck className="size-3.5 text-brand" aria-hidden="true" />
            {roleLabel(profile.platform_role)}
          </span>
          {location ? (
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="size-3.5 text-brand" aria-hidden="true" />
              {location}
            </span>
          ) : null}
          {profile.email ? (
            <span className="inline-flex items-center gap-1.5">
              <Mail className="size-3.5 text-brand" aria-hidden="true" />
              {profile.email}
            </span>
          ) : null}
          <span className="inline-flex items-center gap-1.5">
            <CalendarDays className="size-3.5 text-brand" aria-hidden="true" />
            Joined {formatDate(profile.created_at)}
          </span>
        </div>

        {!isPrivate ? (
          <div className="mt-5 grid grid-cols-2 overflow-hidden rounded-xl bg-muted/20 ring-1 ring-border/20 sm:grid-cols-4 dark:ring-white/8">
            <ProfileStat label="rooms" value={profile.issue_count} />
            <ProfileStat label="comments" value={profile.comment_count} />
            <ProfileStat label="followers" value={profile.follower_count} />
            <ProfileStat label="following" value={profile.following_count} />
          </div>
        ) : null}
      </header>

      {isPrivate ? (
        <section className="px-4 py-8">
          <div className="rounded-xl bg-muted/18 p-5 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-sm font-bold">This profile is private</p>
            <p className="mt-2 max-w-lg text-sm leading-6 text-muted-foreground">
              Public details and contribution history are hidden by this user.
            </p>
          </div>
        </section>
      ) : (
        <>
          <section className="grid gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-2 dark:border-white/8">
            <ProfilePanel
              icon={<Sparkles className="size-3.5" aria-hidden="true" />}
              title="Focus areas"
              items={profile.interest_topics}
              emptyText="No focus areas added yet."
            />
            <ProfilePanel
              icon={<Languages className="size-3.5" aria-hidden="true" />}
              title="Languages"
              items={profile.preferred_languages}
              emptyText="No public languages added yet."
            />
          </section>

          <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
            <div className="mb-4 flex items-center gap-2 text-sm font-bold">
              <FileText className="size-4 text-brand" aria-hidden="true" />
              Contribution summary
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <SummaryCard
                title="Issue rooms started"
                detail="Approved public rooms opened by this profile."
                value={profile.issue_count}
              />
              <SummaryCard
                title="Discussion comments"
                detail="Visible discussion updates and replies."
                value={profile.comment_count}
              />
            </div>
          </section>

          <section className="pb-24">
            <div className="flex items-center gap-2 border-b border-border/35 px-4 py-4 text-sm font-bold dark:border-white/8">
              <MessageCircle className="size-4 text-brand" aria-hidden="true" />
              Issue rooms started
            </div>
            {createdRooms.length ? (
              createdRooms.map((issue) => <IssueCard key={issue.slug} issue={issue} />)
            ) : (
              <div className="px-4 py-8 text-sm text-muted-foreground">
                This profile has not started a public issue room yet.
              </div>
            )}
          </section>
        </>
      )}
    </article>
  );
}

function ProfileStat({ label, value }: { label: string; value: number }) {
  return (
    <div className="border-r border-border/20 p-3 last:border-r-0 dark:border-white/8">
      <p className="text-sm font-black sm:text-base">{value}</p>
      <p className="text-[10px] font-semibold text-muted-foreground sm:text-[11px]">
        {label}
      </p>
    </div>
  );
}

function ProfilePanel({
  icon,
  title,
  items,
  emptyText,
}: {
  icon: ReactNode;
  title: string;
  items: string[];
  emptyText: string;
}) {
  return (
    <div className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand">
        {icon}
        {title}
      </p>
      <div className="mt-4 flex flex-wrap gap-2">
        {items.length ? (
          items.map((item) => (
            <span
              key={item}
              className="rounded-full bg-brand/10 px-3 py-1.5 text-xs font-bold text-brand"
            >
              {item}
            </span>
          ))
        ) : (
          <span className="text-xs font-semibold text-muted-foreground">
            {emptyText}
          </span>
        )}
      </div>
    </div>
  );
}

function SummaryCard({
  title,
  detail,
  value,
}: {
  title: string;
  detail: string;
  value: number;
}) {
  return (
    <div className="rounded-xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-bold">{title}</p>
          <p className="mt-1 text-xs leading-5 text-muted-foreground">{detail}</p>
        </div>
        <span className="shrink-0 rounded-full bg-brand/10 px-3 py-1 text-xs font-black text-brand">
          {value}
        </span>
      </div>
    </div>
  );
}

function roleLabel(role: string) {
  if (role === "admin") return "Admin";
  if (role === "moderator") return "Moderator";
  return "Croxz user";
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}
