"use client";

import { Icon } from "@iconify/react";
import { ChevronDown } from "lucide-react";
import { useMemo, useState } from "react";

import { cn } from "@/lib/utils";

import { Section } from "../../ui/section";

const faqGroups = [
  {
    label: "Issue rooms",
    icon: "material-symbols:crisis-alert",
    count: "4",
  },
  {
    label: "Credits",
    icon: "material-symbols:toll",
    count: "5",
  },
  {
    label: "Moderation",
    icon: "material-symbols:verified-user",
    count: "4",
  },
  {
    label: "Roles",
    icon: "material-symbols:groups",
  },
  {
    label: "Scope",
    icon: "material-symbols:travel-explore",
  },
] as const;

const faqs = [
  {
    group: "Issue rooms",
    question: "Can normal users create issues directly?",
    answer:
      "No. Normal users request issues. Moderators check duplicates, evidence, scope, location, urgency, and public value before an issue becomes public.",
  },
  {
    group: "Issue rooms",
    question: "What is an issue room?",
    answer:
      "An issue room is one public problem with one focused record: evidence, affected people, discussion, expert notes, legal help, public actions, meetups, responsible departments, and progress history.",
  },
  {
    group: "Issue rooms",
    question: "Can an issue be local, state-wide, or India-wide?",
    answer:
      "Yes. Croxz can support ward, village, district, state, sector, and India-wide issues. The location level should match the real problem, not the loudest discussion.",
  },
  {
    group: "Issue rooms",
    question: "What happens when people request duplicate issues?",
    answer:
      "Moderators can merge duplicate requests into the strongest existing room, attach useful evidence, and redirect people so the movement does not split into scattered copies.",
  },
  {
    group: "Credits",
    question: "What are credits in Croxz?",
    answer:
      "Credits are a participation budget. They stop random commenting and spam by limiting low-quality activity while still allowing real people to support, submit evidence, mark themselves affected, and join focused discussion.",
  },
  {
    group: "Credits",
    question: "How do users earn more credits?",
    answer:
      "Users earn trust and higher limits through verified behavior: useful evidence, accurate location reports, respectful discussion, accepted corrections, attendance in issue meetups, and moderator-confirmed contribution quality.",
  },
  {
    group: "Credits",
    question: "Can credits be bought?",
    answer:
      "Not in the core model. Credits should protect civic quality, so they should be earned through trust and contribution. Paid boosts would risk turning public accountability into influence buying.",
  },
  {
    group: "Credits",
    question: "What if an affected person has low credits?",
    answer:
      "Affected-person actions should have priority paths. A user can mark themselves affected, submit basic proof, and ask for moderator review even when normal discussion credits are limited.",
  },
  {
    group: "Credits",
    question: "Can credits decrease?",
    answer:
      "Yes. Irrelevant posts, repeated claims without evidence, harassment, duplicate spam, coordinated manipulation, and ignored moderator warnings can reduce credits or restrict actions temporarily.",
  },
  {
    group: "Moderation",
    question: "How will Croxz avoid becoming random social media?",
    answer:
      "Posts must belong to issue rooms. AI can screen relevance, duplication, abuse, and evidence quality, but human moderators make final decisions for visibility, escalation, merging, and penalties.",
  },
  {
    group: "Moderation",
    question: "Can admins create issues?",
    answer:
      "Yes, but admin-created issues still need approval from two other moderators with written reasons. This keeps powerful users from bypassing the public-value check.",
  },
  {
    group: "Moderation",
    question: "Who has the final decision on sensitive issues?",
    answer:
      "A final review council should handle sensitive or disputed cases. It can include senior moderators, legal reviewers, subject experts, and audit logs so the decision is accountable.",
  },
  {
    group: "Moderation",
    question: "Can users challenge a moderation or role decision?",
    answer:
      "Yes. Users should be able to raise a review request with reasons and evidence. The appeal should be visible to reviewers, time-bound, and recorded in the moderation audit trail.",
  },
  {
    group: "Moderation",
    question: "What happens if a fake issue gets listed?",
    answer:
      "Newly listed issues should have a 24-hour challenge window. During that time, users can mark an issue as possibly fake with a reason and evidence. This does not instantly delete the issue; it sends the issue into moderator review, where it can be kept, disputed, merged, returned for more evidence, or removed with a written reason.",
  },
  {
    group: "Roles",
    question: "How do people become lawyers, experts, activists, or moderators?",
    answer:
      "Users start as normal users. Special roles require application or referral, credential checks where relevant, contribution history, community signal, and moderator approval. Trusted referrals can speed up review but should not skip verification.",
  },
  {
    group: "Roles",
    question: "Can a role be removed?",
    answer:
      "Yes. If someone misuses a role, gives misleading guidance, attacks people, or stops following the role standard, users can report it and moderators can restrict, suspend, or remove that role.",
  },
  {
    group: "Roles",
    question: "What can lawyers and experts do inside an issue room?",
    answer:
      "They can add notes, explain rights or process, identify missing documents, suggest lawful next steps, review evidence quality, and help people understand what responsible departments must answer.",
  },
  {
    group: "Roles",
    question: "Can moderators create live discussions or debate streams?",
    answer:
      "Yes. Moderators and admins can create issue-related discussion streams or online meetups when the room needs structured public conversation, expert input, or a coordinated next action.",
  },
  {
    group: "Scope",
    question: "What kind of public problems can Croxz support?",
    answer:
      "Croxz is built for public problems that need evidence, coordination, and accountability: floods, health, education, water, sanitation, public funds, safety, rights, governance, and any issue where people need a focused public record.",
  },
  {
    group: "Scope",
    question: "What is the long-term vision?",
    answer:
      "Start with focused civic issue rooms, prove that evidence-led action works, then expand into a broader social network where normal conversation still respects trust, accountability, and public value.",
  },
] as const;

type FaqGroup = (typeof faqGroups)[number]["label"];

export default function FAQ() {
  const [activeGroup, setActiveGroup] = useState<FaqGroup>("Issue rooms");
  const [openQuestion, setOpenQuestion] = useState<string | null>(null);

  const activeFaqs = useMemo(
    () => faqs.filter((faq) => faq.group === activeGroup),
    [activeGroup],
  );

  function selectGroup(group: FaqGroup) {
    setActiveGroup(group);
    setOpenQuestion(null);
  }

  return (
    <Section id="faq" className="overflow-hidden">
      <div className="mx-auto grid max-w-container gap-10 lg:min-h-[720px] lg:grid-cols-[0.72fr_1.28fr]">
        <div className="lg:sticky lg:top-28 lg:min-h-[720px] lg:self-start">
          <p className="text-sm font-semibold text-brand">FAQ</p>
          <h2 className="mt-4 max-w-md text-3xl font-semibold leading-tight sm:text-5xl">
            Designed for focus before scale.
          </h2>
          <p className="mt-5 max-w-md text-sm font-medium leading-6 text-muted-foreground">
            Croxz should grow without becoming another noisy feed. These rules
            explain how issue requests, credits, roles, and moderation keep the
            platform useful.
          </p>

          <div
            className="mt-8 grid gap-2 sm:grid-cols-2 lg:grid-cols-1"
            role="tablist"
            aria-label="FAQ topics"
          >
            {faqGroups.map((group) => (
              <button
                key={group.label}
                type="button"
                role="tab"
                aria-selected={activeGroup === group.label}
                aria-controls="faq-topic-panel"
                onClick={() => selectGroup(group.label)}
                className={cn(
                  "flex items-center justify-between rounded-xl p-3 text-left transition duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] hover:-translate-y-0.5",
                  activeGroup === group.label
                    ? "bg-brand/10 ring-1 ring-brand/30 shadow-[0_0_28px_color-mix(in_oklch,var(--brand)_18%,transparent)]"
                    : "bg-background/65 ring-1 ring-border/25 hover:bg-muted/35 dark:ring-white/8",
                )}
              >
                <div className="flex items-center gap-3">
                  <span className="flex size-9 items-center justify-center rounded-lg bg-brand/10 text-brand">
                    <Icon icon={group.icon} className="size-5" aria-hidden="true" />
                  </span>
                  <span className="text-sm font-semibold text-foreground">
                    {group.label}
                  </span>
                </div>
                <span className="rounded-full bg-muted/60 px-2 py-1 text-[10px] font-semibold text-muted-foreground">
                  {faqs.filter((faq) => faq.group === group.label).length} topics
                </span>
              </button>
            ))}
          </div>
        </div>

        <div
          id="faq-topic-panel"
          role="tabpanel"
          className="flex min-h-[560px] flex-col rounded-2xl bg-card/70 p-2 shadow-2xl ring-1 ring-border/30 lg:h-[720px] lg:min-h-0 dark:ring-white/10"
        >
          <div className="shrink-0 flex items-center justify-between gap-4 border-b border-border/35 px-4 py-4 dark:border-white/8">
            <div>
              <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-brand">
                Current topic
              </p>
              <h3 className="mt-1 text-xl font-semibold text-foreground">
                {activeGroup}
              </h3>
            </div>
            <span className="rounded-full bg-brand/10 px-3 py-1 text-xs font-semibold text-brand">
              {activeFaqs.length} questions
            </span>
          </div>

          <div key={activeGroup} className="faq-topic-enter min-h-0 lg:flex-1 lg:overflow-y-auto lg:pr-1">
            {activeFaqs.map((faq) => {
              const isOpen = openQuestion === faq.question;

              return (
                <div
                  key={`${activeGroup}-${faq.question}`}
                  className="border-b border-border/35 last:border-b-0 dark:border-white/8"
                >
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setOpenQuestion(isOpen ? null : faq.question)}
                    className="flex w-full cursor-pointer items-start justify-between gap-4 rounded-xl px-4 py-5 text-left transition duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] hover:bg-muted/35"
                  >
                    <div>
                      <div className="mb-2 inline-flex rounded-full bg-brand/10 px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] text-brand">
                        {faq.group}
                      </div>
                      <h3 className="text-base font-semibold leading-6 text-foreground sm:text-lg">
                        {faq.question}
                      </h3>
                    </div>
                    <span
                      className={cn(
                        "mt-1 flex size-8 shrink-0 items-center justify-center rounded-lg bg-background/70 text-muted-foreground ring-1 ring-border/20 transition duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] dark:ring-white/8",
                        isOpen && "rotate-180 text-brand",
                      )}
                    >
                      <ChevronDown className="size-4" aria-hidden="true" />
                    </span>
                  </button>
                  <div
                    className={cn(
                      "grid overflow-hidden transition-[grid-template-rows,opacity] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]",
                      isOpen
                        ? "grid-rows-[1fr] opacity-100"
                        : "grid-rows-[0fr] opacity-0",
                    )}
                  >
                    <div className="min-h-0 overflow-hidden">
                      <p className="max-w-3xl px-4 pb-6 pt-0 text-sm font-medium leading-7 text-muted-foreground">
                        {faq.answer}
                      </p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </Section>
  );
}
