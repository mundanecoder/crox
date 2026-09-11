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

export type IssueUrgencyLevel = "low" | "medium" | "high" | "emergency";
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
