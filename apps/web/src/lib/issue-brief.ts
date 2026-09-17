export type IssueType =
  | "service_failure"
  | "public_safety_risk"
  | "corruption_or_fund_misuse"
  | "environmental_harm"
  | "rights_violation"
  | "infrastructure_damage"
  | "administrative_neglect"
  | "emergency_response_failure"
  | "public_health_risk"
  | "other";

export type RoomType =
  | "issue"
  | "policy"
  | "bill"
  | "public_topic"
  | "personal_case"
  | "institution_watch"
  | "explainer"
  | "event";

export type RoomIntent =
  | "action_needed"
  | "discussion_only"
  | "fact_checking"
  | "public_awareness"
  | "policy_understanding"
  | "personal_support"
  | "monitoring";

export type IssueUrgencyLevel = "low" | "medium" | "high" | "emergency";
export type IssueOwnershipMode = "public_issue" | "personal_issue";
export type IssueCommentPolicy =
  | "disabled"
  | "moderators_only"
  | "approved_contributors"
  | "public_after_moderation"
  | "public_open";
export type IssueEvidencePolicy =
  | "disabled"
  | "owner_only"
  | "moderators_only"
  | "approved_contributors"
  | "public_after_moderation";
export type IssueClipPolicy =
  | "disabled"
  | "moderators_only"
  | "approved_contributors"
  | "public_after_moderation";
export type IssueCreatorIdentityPolicy =
  | "show_creator"
  | "hide_creator_publicly"
  | "moderators_only";
export type AffectedGroup =
  | "residents"
  | "students"
  | "patients"
  | "commuters"
  | "animals"
  | "workers"
  | "farmers"
  | "children"
  | "senior_citizens"
  | "local_businesses"
  | "other";

export type DesiredOutcome =
  | "repair"
  | "inspection"
  | "public_reply"
  | "legal_review"
  | "rti"
  | "cleanup"
  | "rescue"
  | "audit"
  | "hearing"
  | "media_coverage";

export const roomTypeOptions: Array<{
  value: RoomType;
  label: string;
  hint: string;
}> = [
  {
    value: "issue",
    label: "Public issue",
    hint: "A civic problem where people may expect action, evidence, and accountability.",
  },
  {
    value: "policy",
    label: "Policy discussion",
    hint: "A government policy, rule, scheme, or public decision that needs context.",
  },
  {
    value: "bill",
    label: "Bill or law",
    hint: "A proposed or active law that people need to understand and discuss.",
  },
  {
    value: "public_topic",
    label: "Public topic",
    hint: "A civic topic where people need facts, sources, and focused discussion.",
  },
  {
    value: "personal_case",
    label: "Personal case",
    hint: "A personal matter that needs public attention while keeping stronger owner control.",
  },
  {
    value: "institution_watch",
    label: "Institution watch",
    hint: "Track decisions, promises, documents, and public claims from an institution.",
  },
  {
    value: "explainer",
    label: "Explainer",
    hint: "A factual room that helps people understand a complex public subject.",
  },
  {
    value: "event",
    label: "Event room",
    hint: "A room for a public meeting, hearing, protest, deadline, or civic event.",
  },
];

export const roomIntentOptions: Array<{
  value: RoomIntent;
  label: string;
  hint: string;
}> = [
  {
    value: "action_needed",
    label: "Action needed",
    hint: "The room should help move toward a public response, fix, review, or decision.",
  },
  {
    value: "discussion_only",
    label: "Discussion only",
    hint: "The room is mainly for structured public conversation and understanding.",
  },
  {
    value: "fact_checking",
    label: "Fact checking",
    hint: "The room should compare claims with sources, records, or visible evidence.",
  },
  {
    value: "public_awareness",
    label: "Public awareness",
    hint: "The room should make a public-interest topic easier to discover and follow.",
  },
  {
    value: "policy_understanding",
    label: "Policy understanding",
    hint: "The room should explain what a rule, scheme, policy, or bill means.",
  },
  {
    value: "personal_support",
    label: "Personal support",
    hint: "The room should support a creator-owned case with restricted public contribution.",
  },
  {
    value: "monitoring",
    label: "Monitoring",
    hint: "The room should track an institution, promise, deadline, or public process over time.",
  },
];

export const issueTypeOptions: Array<{
  value: IssueType;
  label: string;
  hint: string;
}> = [
  {
    value: "service_failure",
    label: "Service failure",
    hint: "A public service is missing, delayed, broken, or inaccessible.",
  },
  {
    value: "public_safety_risk",
    label: "Public safety risk",
    hint: "People face injury, danger, unsafe access, or avoidable harm.",
  },
  {
    value: "corruption_or_fund_misuse",
    label: "Corruption or fund misuse",
    hint: "Public money, contracts, or power may be misused.",
  },
  {
    value: "environmental_harm",
    label: "Environmental harm",
    hint: "Land, water, forests, animals, or local ecology may be harmed.",
  },
  {
    value: "rights_violation",
    label: "Rights violation",
    hint: "People may be denied lawful access, dignity, safety, or due process.",
  },
  {
    value: "infrastructure_damage",
    label: "Infrastructure damage",
    hint: "Roads, bridges, drains, schools, hospitals, or utilities are damaged.",
  },
  {
    value: "administrative_neglect",
    label: "Administrative neglect",
    hint: "Repeated complaints, files, or duties appear ignored.",
  },
  {
    value: "emergency_response_failure",
    label: "Emergency response failure",
    hint: "Urgent response, rescue, relief, or repair has failed or stalled.",
  },
  {
    value: "public_health_risk",
    label: "Public health risk",
    hint: "Illness, contamination, sanitation, or healthcare access is involved.",
  },
  {
    value: "other",
    label: "Other",
    hint: "Use only when none of the structured issue types fit.",
  },
];

export const urgencyOptions: Array<{
  value: IssueUrgencyLevel;
  label: string;
  hint: string;
}> = [
  {
    value: "low",
    label: "Low",
    hint: "Important but not time-sensitive",
  },
  {
    value: "medium",
    label: "Medium",
    hint: "Requires attention soon",
  },
  {
    value: "high",
    label: "High",
    hint: "Significant ongoing harm or risk",
  },
  {
    value: "emergency",
    label: "Emergency",
    hint: "Immediate threat to life, safety, or serious damage",
  },
];

export const issueOwnershipOptions: Array<{
  value: IssueOwnershipMode;
  label: string;
  summary: string;
  consequence: string;
}> = [
  {
    value: "public_issue",
    label: "Public issue",
    summary:
      "A civic or public-interest problem affecting a place, service, institution, public money, safety, or environment.",
    consequence:
      "After approval, this becomes a public record. Your identity can be hidden, but the issue room may remain visible.",
  },
  {
    value: "personal_issue",
    label: "Personal issue seeking public attention",
    summary:
      "A case involving you, your family, property, documents, workplace, benefits, or direct personal harm.",
    consequence:
      "You remain the case owner. Public contributions are restricted by default and you can request closure later.",
  },
];

export const commentPolicyOptions: Array<{
  value: IssueCommentPolicy;
  label: string;
}> = [
  { value: "disabled", label: "Comments off" },
  { value: "moderators_only", label: "Moderators only" },
  { value: "approved_contributors", label: "Approved contributors" },
  { value: "public_after_moderation", label: "Public, reviewed first" },
  { value: "public_open", label: "Public, visible immediately" },
];

export const evidencePolicyOptions: Array<{
  value: IssueEvidencePolicy;
  label: string;
}> = [
  { value: "disabled", label: "Evidence off" },
  { value: "owner_only", label: "Owner only" },
  { value: "moderators_only", label: "Moderators only" },
  { value: "approved_contributors", label: "Approved contributors" },
  { value: "public_after_moderation", label: "Public, reviewed first" },
];

export const clipPolicyOptions: Array<{
  value: IssueClipPolicy;
  label: string;
}> = [
  { value: "disabled", label: "Clips off" },
  { value: "moderators_only", label: "Moderators only" },
  { value: "approved_contributors", label: "Approved contributors" },
  { value: "public_after_moderation", label: "Public, reviewed first" },
];

export const creatorIdentityPolicyOptions: Array<{
  value: IssueCreatorIdentityPolicy;
  label: string;
}> = [
  { value: "show_creator", label: "Show creator publicly" },
  { value: "hide_creator_publicly", label: "Hide creator publicly" },
  { value: "moderators_only", label: "Visible only to moderators" },
];

export function defaultIssuePolicies(mode: IssueOwnershipMode): {
  comments_policy: IssueCommentPolicy;
  evidence_policy: IssueEvidencePolicy;
  clips_policy: IssueClipPolicy;
  creator_identity_policy: IssueCreatorIdentityPolicy;
} {
  if (mode === "personal_issue") {
    return {
      comments_policy: "moderators_only",
      evidence_policy: "owner_only",
      clips_policy: "disabled",
      creator_identity_policy: "hide_creator_publicly",
    };
  }
  return {
    comments_policy: "public_open",
    evidence_policy: "approved_contributors",
    clips_policy: "approved_contributors",
    creator_identity_policy: "hide_creator_publicly",
  };
}

export function issueOwnershipLabel(value: IssueOwnershipMode | null | undefined) {
  return (
    issueOwnershipOptions.find((option) => option.value === value)?.label ??
    "Public issue"
  );
}

export function roomPolicyLabel(
  value:
    | IssueCommentPolicy
    | IssueEvidencePolicy
    | IssueClipPolicy
    | IssueCreatorIdentityPolicy
    | null
    | undefined,
) {
  return (
    [
      ...commentPolicyOptions,
      ...evidencePolicyOptions,
      ...clipPolicyOptions,
      ...creatorIdentityPolicyOptions,
    ].find((option) => option.value === value)?.label ?? "Not configured"
  );
}

export const affectedGroupOptions: Array<{
  value: AffectedGroup;
  label: string;
}> = [
  { value: "residents", label: "Residents" },
  { value: "students", label: "Students" },
  { value: "patients", label: "Patients" },
  { value: "commuters", label: "Commuters" },
  { value: "animals", label: "Animals" },
  { value: "workers", label: "Workers" },
  { value: "farmers", label: "Farmers" },
  { value: "children", label: "Children" },
  { value: "senior_citizens", label: "Senior citizens" },
  { value: "local_businesses", label: "Local businesses" },
  { value: "other", label: "Other" },
];

export const desiredOutcomeOptions: Array<{
  value: DesiredOutcome;
  label: string;
}> = [
  { value: "repair", label: "Repair" },
  { value: "inspection", label: "Inspection" },
  { value: "public_reply", label: "Public reply" },
  { value: "legal_review", label: "Legal review" },
  { value: "rti", label: "RTI" },
  { value: "cleanup", label: "Cleanup" },
  { value: "rescue", label: "Rescue" },
  { value: "audit", label: "Audit" },
  { value: "hearing", label: "Hearing" },
  { value: "media_coverage", label: "Media coverage" },
];

export function issueTypeLabel(value: IssueType | "" | null | undefined) {
  return issueTypeOptions.find((option) => option.value === value)?.label ?? null;
}

export function roomTypeLabel(value: RoomType | "" | null | undefined) {
  return roomTypeOptions.find((option) => option.value === value)?.label ?? "Room";
}

export function roomIntentLabel(value: RoomIntent | "" | null | undefined) {
  return roomIntentOptions.find((option) => option.value === value)?.label ?? null;
}

export function defaultRoomIntentForType(roomType: RoomType): RoomIntent {
  if (roomType === "policy" || roomType === "bill" || roomType === "explainer") {
    return "policy_understanding";
  }
  if (roomType === "personal_case") return "personal_support";
  if (roomType === "institution_watch") return "monitoring";
  if (roomType === "public_topic") return "discussion_only";
  return "action_needed";
}

export function roomTypeNeedsIssueFrame(roomType: RoomType | "" | null | undefined) {
  return roomType === "issue" || roomType === "personal_case";
}

export function urgencyLabel(value: IssueUrgencyLevel | "" | null | undefined) {
  return urgencyOptions.find((option) => option.value === value)?.label ?? null;
}

export function affectedGroupLabel(value: string) {
  return (
    affectedGroupOptions.find((option) => option.value === value)?.label ??
    value.replaceAll("_", " ")
  );
}

export function desiredOutcomeLabel(value: string) {
  return (
    desiredOutcomeOptions.find((option) => option.value === value)?.label ??
    value.replaceAll("_", " ")
  );
}

export function toggleCaseListValue<T extends string>(values: T[], value: T): T[] {
  if (values.includes(value)) {
    return values.filter((item) => item !== value);
  }
  return [...values, value];
}
