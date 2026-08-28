import {
  Award,
  BadgeCheck,
  CheckCircle2,
  Coins,
  FileText,
  Gauge,
  MapPin,
  ShieldCheck,
  TrendingUp,
  Zap,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { IssueCard } from "@/components/app/issue-card";
import { Button } from "@/components/ui/button";
import { creditActivity, issueRooms, userProfile } from "@/lib/crox-data";

export default function ProfilePage() {
  const creditPercent = Math.round(
    (userProfile.credits.available / userProfile.credits.dailyLimit) * 100,
  );

  return (
    <>
      <header className="border-b border-border/35 bg-background px-4 py-5 dark:border-white/8">
        <div className="h-32 rounded-3xl bg-[radial-gradient(circle_at_35%_20%,color-mix(in_oklch,var(--brand)_28%,transparent),transparent_38%),linear-gradient(135deg,color-mix(in_oklch,var(--brand)_18%,transparent),transparent)] ring-1 ring-border/25 dark:ring-white/8" />
        <div className="-mt-10 flex items-end justify-between gap-4 px-2">
          <div>
            <div className="flex size-20 items-center justify-center rounded-3xl bg-brand text-2xl font-black text-primary-foreground shadow-xl shadow-brand/20 ring-4 ring-background">
              ND
            </div>
            <div className="mt-4">
              <div className="flex items-center gap-2">
                <h1 className="font-serif text-3xl font-semibold">{userProfile.name}</h1>
                <BadgeCheck className="size-5 text-brand" aria-hidden="true" />
              </div>
              <p className="text-sm font-semibold text-muted-foreground">@{userProfile.handle}</p>
            </div>
          </div>
          <Button variant="secondary">Edit profile</Button>
        </div>

        <p className="mt-4 px-2 text-sm leading-6 text-muted-foreground">{userProfile.bio}</p>
        <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 px-2 text-xs font-semibold text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <Award className="size-3.5 text-brand" aria-hidden="true" />
            {userProfile.role}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <MapPin className="size-3.5 text-brand" aria-hidden="true" />
            {userProfile.location}
          </span>
          <span>{userProfile.joined}</span>
        </div>

        <div className="mt-5 grid grid-cols-4 overflow-hidden rounded-2xl bg-muted/20 ring-1 ring-border/20 dark:ring-white/8">
          {userProfile.stats.map((stat) => (
            <div key={stat.label} className="border-r border-border/20 p-3 last:border-r-0 dark:border-white/8">
              <p className="text-base font-black">{stat.value}</p>
              <p className="text-[11px] font-semibold text-muted-foreground">{stat.label}</p>
            </div>
          ))}
        </div>
      </header>

      <section className="grid grid-cols-3 border-b border-border/35 text-center text-sm font-bold dark:border-white/8">
        <button className="border-b-2 border-brand px-4 py-3 text-brand">Activity</button>
        <button className="px-4 py-3 text-muted-foreground hover:text-foreground">Evidence</button>
        <button className="px-4 py-3 text-muted-foreground hover:text-foreground">Credits</button>
      </section>

      <section className="border-b border-border/35 px-4 py-4 dark:border-white/8">
        <div className="grid gap-3 sm:grid-cols-3">
          <MiniCard icon={Coins} label="Available credits" value={`${userProfile.credits.available}`} />
          <MiniCard icon={FileText} label="Evidence accepted" value="18 items" />
          <MiniCard icon={ShieldCheck} label="Trust score" value={`${userProfile.credits.trustScore}/100`} />
        </div>
      </section>

      <section className="grid gap-4 border-b border-border/35 px-4 py-5 md:grid-cols-[1.15fr_0.85fr] dark:border-white/8">
        <div className="rounded-3xl bg-brand/10 p-5 ring-1 ring-brand/15">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand">
                <Coins className="size-3.5" aria-hidden="true" />
                Civic credits
              </p>
              <h2 className="mt-3 font-serif text-2xl font-semibold">Use credits where your voice matters.</h2>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">
                Credits limit random posting and reward useful civic work. Better evidence, helpful replies, and verified local action increase your daily capacity.
              </p>
            </div>
            <div className="shrink-0 rounded-2xl bg-background/70 px-4 py-3 text-center ring-1 ring-border/20 dark:ring-white/8">
              <p className="text-2xl font-black">{userProfile.credits.available}</p>
              <p className="text-[11px] font-bold text-muted-foreground">left today</p>
            </div>
          </div>

          <div className="mt-5">
            <div className="mb-2 flex items-center justify-between text-xs font-bold text-muted-foreground">
              <span>Daily use</span>
              <span>
                {userProfile.credits.usedToday}/{userProfile.credits.dailyLimit} used
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-background/70 ring-1 ring-border/20 dark:ring-white/8">
              <div
                className="h-full rounded-full bg-brand"
                style={{ width: `${creditPercent}%` }}
              />
            </div>
          </div>

          <div className="mt-5 grid gap-2 sm:grid-cols-3">
            <CreditRule icon={Zap} label="Comment" value="-3" />
            <CreditRule icon={FileText} label="Evidence" value="+8 to +15" />
            <CreditRule icon={CheckCircle2} label="Helpful mark" value="+2" />
          </div>
        </div>

        <div className="rounded-3xl bg-muted/20 p-5 ring-1 ring-border/20 dark:ring-white/8">
          <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-brand">
            <Gauge className="size-3.5" aria-hidden="true" />
            Trust path
          </p>
          <h2 className="mt-3 text-base font-bold">Normal user</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Your current activity is strong enough to prepare for the next role review.
          </p>
          <div className="mt-4 rounded-2xl bg-background/64 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Next unlock
            </p>
            <p className="mt-2 text-sm font-bold">{userProfile.credits.nextUnlock}</p>
          </div>
          <Button className="mt-4 w-full bg-brand text-primary-foreground hover:bg-brand/90">
            View role requirements
          </Button>
        </div>
      </section>

      <section className="border-b border-border/35 px-4 py-5 dark:border-white/8">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Credit activity</p>
            <h2 className="mt-1 text-base font-bold">Recent changes</h2>
          </div>
          <TrendingUp className="size-5 text-brand" aria-hidden="true" />
        </div>
        <div className="divide-y divide-border/20 overflow-hidden rounded-3xl bg-muted/20 ring-1 ring-border/20 dark:divide-white/8 dark:ring-white/8">
          {creditActivity.map((item) => (
            <div key={`${item.action}-${item.detail}`} className="flex items-center justify-between gap-4 px-4 py-3">
              <div className="min-w-0">
                <p className="text-sm font-bold">{item.action}</p>
                <p className="mt-1 text-xs leading-5 text-muted-foreground">{item.detail}</p>
              </div>
              <span
                className={
                  item.tone === "positive"
                    ? "shrink-0 rounded-full bg-brand/10 px-3 py-1 text-xs font-black text-brand"
                    : "shrink-0 rounded-full bg-muted px-3 py-1 text-xs font-black text-muted-foreground"
                }
              >
                {item.value}
              </span>
            </div>
          ))}
        </div>
      </section>

      {issueRooms.slice(0, 2).map((issue) => (
        <IssueCard key={issue.slug} issue={issue} />
      ))}
    </>
  );
}

function CreditRule({
  icon: Icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-2xl bg-background/64 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <Icon className="size-4 text-brand" aria-hidden="true" />
      <p className="mt-2 text-sm font-black">{value}</p>
      <p className="mt-1 text-[11px] font-semibold text-muted-foreground">{label}</p>
    </div>
  );
}

function MiniCard({
  icon: Icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-2xl bg-muted/20 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <Icon className="size-4 text-brand" aria-hidden="true" />
      <p className="mt-3 text-sm font-bold">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{label}</p>
    </div>
  );
}
