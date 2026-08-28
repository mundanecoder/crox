import {
  Award,
  BadgeCheck,
  FileText,
  Languages,
  MapPin,
  MessageCircle,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { notFound } from "next/navigation";

import { IssueCard } from "@/components/app/issue-card";
import {
  civicPosts,
  civicProfiles,
  getCivicProfile,
  issueRooms,
} from "@/lib/crox-data";

export function generateStaticParams() {
  return civicProfiles.map((profile) => ({ handle: profile.handle }));
}

export default async function PublicProfilePage({
  params,
}: {
  params: Promise<{ handle: string }>;
}) {
  const { handle } = await params;
  const profile = getCivicProfile(handle);

  if (!profile) notFound();

  const createdIssues = issueRooms.filter(
    (issue) => issue.createdByHandle === profile.handle,
  );
  const posts = civicPosts.filter((post) => post.authorHandle === profile.handle);

  return (
    <>
      <article>
        <header className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
          <div className="h-28 rounded-3xl bg-[radial-gradient(circle_at_28%_20%,color-mix(in_oklch,var(--brand)_28%,transparent),transparent_34%),linear-gradient(135deg,color-mix(in_oklch,var(--brand)_16%,transparent),transparent)] ring-1 ring-border/25 dark:ring-white/8" />

          <div className="-mt-9 flex items-end justify-between gap-4 px-2">
            <div className="min-w-0">
              <div className="flex size-18 items-center justify-center rounded-3xl bg-brand text-xl font-black text-primary-foreground shadow-xl shadow-brand/20 ring-4 ring-background">
                {profile.initials}
              </div>
              <div className="mt-4 min-w-0">
                <div className="flex min-w-0 items-center gap-2">
                  <h1 className="truncate font-serif text-2xl font-semibold sm:text-3xl">
                    {profile.name}
                  </h1>
                  <BadgeCheck className="size-5 shrink-0 text-brand" aria-hidden="true" />
                </div>
                <p className="text-xs font-semibold text-muted-foreground">
                  @{profile.handle}
                </p>
              </div>
            </div>

            <div className="hidden rounded-2xl bg-muted/20 px-4 py-3 text-right ring-1 ring-border/20 sm:block dark:ring-white/8">
              <p className="text-xl font-black">{profile.trust.score}</p>
              <p className="text-[11px] font-bold text-muted-foreground">trust score</p>
            </div>
          </div>

          <p className="mt-4 px-2 text-sm leading-6 text-muted-foreground">
            {profile.bio}
          </p>

          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 px-2 text-xs font-semibold text-muted-foreground">
            <span className="inline-flex items-center gap-1.5">
              <Award className="size-3.5 text-brand" aria-hidden="true" />
              {profile.role}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="size-3.5 text-brand" aria-hidden="true" />
              {profile.verification}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="size-3.5 text-brand" aria-hidden="true" />
              {profile.location}
            </span>
            <span>{profile.joined}</span>
          </div>

          <div className="mt-5 grid grid-cols-4 overflow-hidden rounded-2xl bg-muted/20 ring-1 ring-border/20 dark:ring-white/8">
            {profile.stats.map((stat) => (
              <div
                key={stat.label}
                className="border-r border-border/20 p-3 last:border-r-0 dark:border-white/8"
              >
                <p className="text-sm font-black sm:text-base">{stat.value}</p>
                <p className="text-[10px] font-semibold text-muted-foreground sm:text-[11px]">
                  {stat.label}
                </p>
              </div>
            ))}
          </div>
        </header>

        <section className="grid gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-2 dark:border-white/8">
          <div className="rounded-3xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand">
              <Sparkles className="size-3.5" aria-hidden="true" />
              Focus areas
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.focus.map((item) => (
                <span
                  key={item}
                  className="rounded-full bg-brand/10 px-3 py-1.5 text-xs font-bold text-brand"
                >
                  {item}
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-3xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand">
              <Languages className="size-3.5" aria-hidden="true" />
              Languages
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.languages.map((item) => (
                <span
                  key={item}
                  className="rounded-full bg-background/70 px-3 py-1.5 text-xs font-bold ring-1 ring-border/20 dark:ring-white/8"
                >
                  {item}
                </span>
              ))}
            </div>
            <p className="mt-4 text-xs leading-5 text-muted-foreground">
              Public profiles show contribution signals only. Special roles still need
              moderator review before they gain extra permissions.
            </p>
          </div>
        </section>

        <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
          <div className="mb-4 flex items-center gap-2 text-sm font-bold">
            <FileText className="size-4 text-brand" aria-hidden="true" />
            Recent contribution
          </div>
          <div className="space-y-3">
            {profile.contributions.map((item) => (
              <div
                key={`${item.title}-${item.value}`}
                className="flex items-center justify-between gap-4 rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
              >
                <div className="min-w-0">
                  <p className="text-sm font-bold">{item.title}</p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    {item.detail}
                  </p>
                </div>
                <span className="shrink-0 rounded-full bg-brand/10 px-3 py-1 text-xs font-black text-brand">
                  {item.value}
                </span>
              </div>
            ))}
          </div>
        </section>

        {posts.length ? (
          <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
            <div className="mb-4 flex items-center gap-2 text-sm font-bold">
              <MessageCircle className="size-4 text-brand" aria-hidden="true" />
              Verified posts
            </div>
            <div className="space-y-3">
              {posts.map((post) => (
                <article
                  key={post.id}
                  className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8"
                >
                  <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                    <span className="font-bold text-foreground">{post.kind}</span>
                    <span>·</span>
                    <span>{post.time}</span>
                  </div>
                  <p className="mt-3 text-sm leading-6">{post.body}</p>
                </article>
              ))}
            </div>
          </section>
        ) : null}

        <section className="pb-24">
          <div className="border-b border-border/35 px-4 py-4 dark:border-white/8">
            <h2 className="text-sm font-bold">Issue rooms started</h2>
          </div>
          {createdIssues.length ? (
            createdIssues.map((issue) => <IssueCard key={issue.slug} issue={issue} />)
          ) : (
            <div className="px-4 py-8 text-sm text-muted-foreground">
              This profile has not started a public issue room yet.
            </div>
          )}
        </section>
      </article>
    </>
  );
}
