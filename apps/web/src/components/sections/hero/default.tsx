import { Icon } from "@iconify/react";
import { ArrowRightIcon } from "lucide-react";
import Image from "next/image";

import { siteConfig } from "@/config/site";

import { Button } from "../../ui/button";
import { Section } from "../../ui/section";
import { IndiaGlobe } from "../india-globe/default";

const issueCards = [
  {
    topic: "Flood response",
    scope: "Assam",
    title: "Assam has been hit by severe floods again",
    status: "Evidence gathering",
    icon: "material-symbols:add-road",
    evidence: "86",
    discussion: "412",
    need: "PWD response",
    affected: "2.4k",
    role: "Local verifier",
    timeline: ["Request accepted", "Evidence gathering", "PWD response pending"],
    meetup: "Public review meet",
    legal: "RTI and duty check",
    expertNote: "Drainage audit needed before repair approval.",
    accountable: "PWD division, ward engineer",
    tags: ["Ambulance access", "School route", "Monsoon flooding"],
    image: "/issues/assam-floods.jpeg",
    creator: {
      name: "N. Deka",
      role: "Civic reporter",
      location: "Barpeta, Assam",
      submitted: "Raised 2h ago",
      status: "Moderator verified profile",
      connectedRoles: ["Affected families", "Lawyer", "Flood expert", "Relief volunteers"],
    },
    liveDiscussion: {
      title: "Assam flood relief room is live",
      host: "Moderated by civic volunteers",
      viewers: "128 listening",
      speakers: "Lawyer, flood expert, local families",
    },
    motionDelay: "0ms",
    className:
      "left-[3%] top-28 z-10 w-[860px] -rotate-[10deg] opacity-55 hidden lg:block",
  },
  {
    topic: "Water",
    scope: "Ward / Bengaluru",
    title: "Contaminated drinking water reported in three lanes",
    status: "Local verification",
    icon: "material-symbols:water-drop",
    evidence: "34",
    discussion: "128",
    need: "Lab report",
    affected: "890",
    role: "Surveyor needed",
    timeline: ["Water samples logged", "Local reports merged", "Lab report needed"],
    meetup: "Resident water hearing",
    legal: "Consumer safety route",
    expertNote: "Compare lab result with local supply schedule.",
    accountable: "Water board, ward office",
    tags: ["Drinking water", "Health risk", "Lab report"],
    motionDelay: "550ms",
    className:
      "left-[35%] top-16 z-20 w-[620px] -rotate-[5deg] opacity-75 hidden md:block",
  },
  {
    topic: "Health",
    scope: "Town / Bihar",
    title: "Primary health centre has no night emergency staff",
    status: "Needs legal help",
    icon: "material-symbols:local-hospital",
    evidence: "19",
    discussion: "76",
    need: "Duty roster",
    affected: "14k",
    role: "Lawyer requested",
    timeline: ["PHC issue approved", "Duty records requested", "Legal route pending"],
    meetup: "Health access call",
    legal: "Duty roster review",
    expertNote: "Check emergency staffing against public health norms.",
    accountable: "PHC officer, district health office",
    tags: ["Emergency care", "Staff shortage", "Patient rights"],
    motionDelay: "1050ms",
    className: "right-[2%] top-28 z-30 w-[920px] rotate-[7deg] hidden md:block",
  },
  {
    topic: "Education",
    scope: "Village / Odisha",
    title: "Government school toilets unusable for months",
    status: "Moderator review",
    icon: "material-symbols:school",
    evidence: "27",
    discussion: "93",
    need: "Block officer",
    affected: "460",
    role: "Moderator review",
    timeline: ["Photos submitted", "Duplicate checked", "Block office tagged"],
    meetup: "Parent-teacher room",
    legal: "School safety duty",
    expertNote: "Separate maintenance failure from budget delay.",
    accountable: "School authority, block education office",
    tags: ["School safety", "Sanitation", "Girls attendance"],
    motionDelay: "0ms",
    className: "",
  },
  {
    topic: "Sanitation",
    scope: "Locality / Delhi",
    title: "Open drain overflowing beside homes and shops",
    status: "Action planned",
    icon: "material-symbols:delete-sweep",
    evidence: "51",
    discussion: "204",
    need: "Survey run",
    affected: "1.1k",
    role: "Activist action",
    timeline: ["Survey drafted", "Ward map added", "Action plan started"],
    meetup: "Ward cleanup planning",
    legal: "Municipal complaint",
    expertNote: "Map overflow source and repeat complaint history.",
    accountable: "Municipality, sanitation contractor",
    tags: ["Open drain", "Public health", "Ward survey"],
    motionDelay: "0ms",
    className: "",
  },
  {
    topic: "Public funds",
    scope: "India-wide",
    title: "Scheme benefit delays need verified state-wise data",
    status: "Research needed",
    icon: "material-symbols:account-balance",
    evidence: "12",
    discussion: "58",
    need: "Data contributors",
    affected: "India",
    role: "Research needed",
    timeline: ["State data requested", "Evidence standard set", "Contributor queue open"],
    meetup: "Data contributor session",
    legal: "Scheme eligibility review",
    expertNote: "Collect state-wise proof before national claim.",
    accountable: "Scheme office, state departments",
    tags: ["Public funds", "Benefit delay", "Data evidence"],
    motionDelay: "0ms",
    className: "",
  },
];

export default function Hero() {
  return (
    <Section className="fade-bottom relative isolate overflow-visible pt-8 pb-0 sm:pt-12 sm:pb-0 md:pt-14 md:pb-0">
      <div className="relative z-10 mx-auto flex max-w-container flex-col gap-12 pt-0 sm:gap-24">
        <div className="flex flex-col items-center gap-5 text-center sm:gap-8">
          <IndiaGlobe />

          <h1 className="animate-appear from-foreground to-foreground relative z-10 inline-block max-w-5xl bg-linear-to-r bg-clip-text text-4xl font-semibold leading-tight text-transparent drop-shadow-2xl sm:text-5xl sm:leading-tight md:text-7xl md:leading-tight">
            By the people, for the people, until public problems cannot be ignored.
          </h1>

          <p className="text-md animate-appear relative z-10 max-w-[760px] font-medium text-muted-foreground opacity-0 delay-100 sm:text-xl">
            Crox turns public issues into rooms for evidence, help, and action.
            People request issues, moderators verify them, and communities keep
            the public record moving.
          </p>

          <div className="animate-appear relative z-10 flex flex-col justify-center gap-4 opacity-0 delay-300 sm:flex-row">
            <Button size="lg" asChild>
              <a href={siteConfig.getStartedUrl}>
                Get Started
                <ArrowRightIcon className="size-4" aria-hidden="true" />
              </a>
            </Button>
            <Button variant="glow" size="lg" asChild>
              <a href="#rooms">View Issue Room Model</a>
            </Button>
          </div>

          <div className="relative w-full pt-2">
            <div className="animate-appear relative mx-auto max-w-6xl rounded-2xl bg-background/88 p-2 opacity-0 shadow-mockup ring-1 ring-border/35 delay-700 dark:ring-white/10">
              <div className="absolute inset-x-20 -top-10 h-56 rounded-full bg-brand-foreground/25 blur-3xl" />
              <div className="relative overflow-hidden rounded-xl bg-card text-left shadow-2xl ring-1 ring-border/25 dark:ring-white/8">
                <div className="grid gap-0">
                  <FeaturedIssue issue={issueCards[0]} />
                </div>
              </div>
            </div>
            <div className="animate-appear-zoom absolute inset-x-0 bottom-0 -z-10 mx-auto h-48 max-w-3xl rounded-full bg-brand-foreground/40 blur-3xl opacity-0 delay-1000" />
          </div>
        </div>
      </div>
    </Section>
  );
}

function FeaturedIssue({ issue }: { issue: (typeof issueCards)[number] }) {
  return (
    <article className="relative overflow-hidden p-5 sm:p-8">
      <div className="issue-screen-grid pointer-events-none absolute inset-0 opacity-20" />
      <div className="relative">
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-2 rounded-full bg-background/55 px-2.5 py-1.5 ring-1 ring-border/20 dark:ring-white/8">
            <span className="flex size-7 items-center justify-center rounded-full bg-brand/10 text-brand">
              <Icon icon={issue.icon} className="size-4" aria-hidden="true" />
            </span>
            <span className="text-xs font-semibold text-foreground">
              {issue.topic} room
            </span>
          </div>
          <span className="rounded-full bg-background/55 px-2.5 py-1.5 text-xs font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
            {issue.scope}
          </span>
          <span className="rounded-full bg-secondary px-2.5 py-1.5 text-xs font-semibold text-secondary-foreground">
            {issue.status}
          </span>
        </div>

        <h2 className="max-w-3xl text-2xl font-semibold leading-tight sm:text-3xl">
          {issue.title}
        </h2>
        <p className="mt-3 max-w-3xl text-sm font-medium leading-6 text-muted-foreground">
          Flood evidence, affected families, relief updates, expert notes, legal
          help, and accountable departments in one public room.
        </p>

        {issue.creator ? <IssueCreator creator={issue.creator} /> : null}

        {issue.liveDiscussion ? (
          <LiveDiscussion discussion={issue.liveDiscussion} />
        ) : null}

        {issue.image ? (
          <div className="mt-6 grid gap-4 rounded-xl bg-background/55 p-3 ring-1 ring-border/20 dark:ring-white/8 md:grid-cols-[280px_1fr]">
            <div className="relative overflow-hidden rounded-lg bg-muted/30">
              <Image
                src={issue.image}
                alt="People travelling by boat through Assam flood water beside a submerged home"
                width={690}
                height={388}
                priority
                className="aspect-[16/10] w-full object-cover"
              />
              <div className="absolute left-3 top-3 inline-flex items-center gap-2 rounded-full bg-background/85 px-3 py-1 text-[11px] font-semibold text-foreground ring-1 ring-border/20 backdrop-blur dark:ring-white/10">
                <Icon
                  icon="material-symbols:image-search"
                  className="size-3.5 text-brand"
                  aria-hidden="true"
                />
                Field evidence
              </div>
            </div>

            <div className="flex flex-col justify-center p-1 md:p-3">
              <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-brand">
                Why this room exists
              </p>
              <p className="mt-2 max-w-xl text-sm font-semibold leading-6 text-foreground">
                Floods in Assam disrupt homes, roads, schools, health access,
                and relief delivery. Crox turns each public claim into a room
                where people can submit proof, coordinate help, and track who
                must respond.
              </p>
              <p className="mt-3 text-xs font-medium leading-5 text-muted-foreground">
                Images, coordinates, local reports, department updates, expert
                notes, and legal routes stay attached to the same issue instead
                of getting lost across chats.
              </p>
            </div>
          </div>
        ) : null}

        <div className="mt-6 flex flex-wrap gap-2">
          <div className="flex shrink-0 gap-2">
            <IssueAction
              icon="material-symbols:volunteer-activism"
              label="Support"
              intent="primary"
            />
            <IssueAction
              icon="material-symbols:personal-injury"
              label="I am affected"
              count={issue.affected}
            />
          </div>
          <IssueMetric
            icon="material-symbols:fact-check"
            value={issue.evidence}
            label="Evidence"
          />
          <IssueMetric
            icon="material-symbols:forum"
            value={issue.discussion}
            label="Discussion"
          />
          <IssueAction
            icon="material-symbols:add-photo-alternate"
            label="Add evidence"
          />
          <IssueAction
            icon="material-symbols:groups"
            label="Join meetup"
            count="Sat"
          />
          <IssueAction
            icon="material-symbols:gavel"
            label="Legal help"
            count="Open"
          />
        </div>

        <div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <RoomSignal
            icon="material-symbols:video-call"
            label="Online meetup"
            value={issue.meetup}
          />
          <RoomSignal
            icon="material-symbols:gavel"
            label="Lawyer help"
            value={issue.legal}
          />
          <RoomSignal
            icon="material-symbols:psychology"
            label="Expert note"
            value={issue.expertNote}
          />
          <RoomSignal
            icon="material-symbols:assignment-ind"
            label="Accountable"
            value={issue.accountable}
          />
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {issue.tags.map((tag) => (
            <span
              key={tag}
              className="rounded-full bg-brand/10 px-3 py-1 text-xs font-semibold text-brand"
            >
              {tag}
            </span>
          ))}
        </div>

        <div className="mt-8 grid gap-4 lg:grid-cols-[1fr_220px]">
          <div className="rounded-xl bg-background/65 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-xs font-semibold text-muted-foreground">
              Progress
            </p>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {issue.timeline.map((item, index) => (
                <div key={item} className="flex items-start gap-3">
                  <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-brand/10 text-[10px] font-semibold text-brand">
                    {index + 1}
                  </span>
                  <span className="text-xs font-medium leading-5">{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl bg-background/65 p-4 ring-1 ring-border/20 dark:ring-white/8">
            <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-brand">
              Help needed
            </p>
            <p className="mt-2 text-sm font-semibold">{issue.need}</p>
            <p className="mt-1 text-xs text-muted-foreground">{issue.role}</p>
          </div>
        </div>
      </div>
    </article>
  );
}

function IssueCreator({
  creator,
}: {
  creator: NonNullable<(typeof issueCards)[number]["creator"]>;
}) {
  return (
    <div className="mt-5 flex flex-wrap items-center gap-3 rounded-xl bg-background/45 px-3 py-2.5 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex size-8 shrink-0 items-center justify-center rounded-full bg-brand/10 text-[11px] font-bold text-brand ring-1 ring-brand/20">
        ND
      </div>

      <div className="min-w-[190px] flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
          <span className="font-semibold text-foreground">
            Created by {creator.name}
          </span>
          <span className="text-muted-foreground">
            {creator.role} · {creator.location} · {creator.submitted}
          </span>
        </div>
      </div>

      <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-2 py-1 text-[10px] font-semibold text-secondary-foreground">
        <Icon icon="material-symbols:verified" className="size-3 text-brand" aria-hidden="true" />
        Verified
      </span>

      <div className="flex flex-wrap gap-1.5">
        {creator.connectedRoles.slice(0, 3).map((role) => (
          <span
            key={role}
            className="rounded-full bg-brand/10 px-2 py-1 text-[10px] font-semibold text-brand"
          >
            {role}
          </span>
        ))}
        <span className="rounded-full bg-muted/50 px-2 py-1 text-[10px] font-semibold text-muted-foreground">
          +1
        </span>
      </div>
    </div>
  );
}

function LiveDiscussion({
  discussion,
}: {
  discussion: NonNullable<(typeof issueCards)[number]["liveDiscussion"]>;
}) {
  return (
    <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-brand/10 px-3 py-3 ring-1 ring-brand/25">
      <div className="flex min-w-0 items-center gap-3">
        <span className="relative flex size-9 shrink-0 items-center justify-center rounded-full bg-brand text-primary-foreground">
          <span className="absolute size-9 animate-ping rounded-full bg-brand/35" />
          <Icon icon="material-symbols:podcasts" className="relative size-5" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-brand px-2 py-0.5 text-[10px] font-semibold uppercase tracking-[0.12em] text-primary-foreground">
              Live now
            </span>
            <p className="truncate text-sm font-semibold text-foreground">
              {discussion.title}
            </p>
          </div>
          <p className="mt-1 text-xs font-medium text-muted-foreground">
            {discussion.host} · {discussion.viewers} · {discussion.speakers}
          </p>
        </div>
      </div>

      <button
        type="button"
        className="inline-flex h-9 shrink-0 items-center gap-2 rounded-full bg-background/80 px-3 text-xs font-semibold text-foreground ring-1 ring-border/20 transition hover:bg-background dark:ring-white/10"
      >
        Join the discussion
        <Icon icon="material-symbols:arrow-forward-rounded" className="size-4" aria-hidden="true" />
      </button>
    </div>
  );
}

function IssueAction({
  icon,
  label,
  count,
  intent = "default",
}: {
  icon: string;
  label: string;
  count?: string;
  intent?: "default" | "primary";
}) {
  return (
    <button
      type="button"
      className={
        intent === "primary"
          ? "inline-flex items-center gap-2 rounded-full bg-brand px-3.5 py-2 text-xs font-semibold text-primary-foreground shadow-lg shadow-brand/15 transition hover:brightness-110"
          : "inline-flex items-center gap-2 rounded-full bg-background/65 px-3.5 py-2 text-xs font-semibold text-foreground ring-1 ring-border/20 transition hover:bg-muted/35 dark:ring-white/8"
      }
    >
      <Icon icon={icon} className="size-4 shrink-0" aria-hidden="true" />
      <span>{label}</span>
      {count ? (
        <span
          className={
            intent === "primary"
              ? "rounded-full bg-background/20 px-1.5 py-0.5 text-[10px]"
              : "rounded-full bg-brand/10 px-1.5 py-0.5 text-[10px] text-brand"
          }
        >
          {count}
        </span>
      ) : null}
    </button>
  );
}

function IssueMetric({
  icon,
  value,
  label,
}: {
  icon: string;
  value: string;
  label: string;
}) {
  return (
    <div className="inline-flex items-center gap-1.5 rounded-full bg-background/65 px-3 py-2 text-xs ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-4 shrink-0 text-brand" aria-hidden="true" />
      <span className="font-semibold text-foreground">{value}</span>
      <span className="font-medium text-muted-foreground">{label}</span>
    </div>
  );
}

function RoomSignal({
  icon,
  label,
  value,
}: {
  icon: string;
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-xl bg-background/65 p-4 ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-5 text-brand" aria-hidden="true" />
      <p className="mt-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-brand">
        {label}
      </p>
      <p className="mt-2 text-xs font-semibold leading-5 text-foreground/90">
        {value}
      </p>
    </div>
  );
}
