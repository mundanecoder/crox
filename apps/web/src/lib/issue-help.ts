export const issueHelpOptions = [
  {
    value: "local_verification",
    label: "Local verification",
    hint: "Someone nearby can confirm the facts.",
  },
  {
    value: "legal_help",
    label: "Legal help",
    hint: "A lawyer should review rights, notices, or next steps.",
  },
  {
    value: "media_coverage",
    label: "Media coverage",
    hint: "A reporter or media person may need to cover this.",
  },
  {
    value: "subject_expert",
    label: "Subject expert",
    hint: "A domain expert should assess the issue.",
  },
  {
    value: "ngo_support",
    label: "NGO / volunteer support",
    hint: "Civil society or volunteers may be useful.",
  },
  {
    value: "government_escalation",
    label: "Government escalation",
    hint: "This may need official department follow-up.",
  },
  {
    value: "emergency_attention",
    label: "Emergency attention",
    hint: "Potential urgent public safety risk.",
  },
] as const;

export type IssueHelpType = (typeof issueHelpOptions)[number]["value"];

const labels = new Map(issueHelpOptions.map((option) => [option.value, option.label]));

export function issueHelpLabel(value: string) {
  return labels.get(value as IssueHelpType) ?? value.replaceAll("_", " ");
}

export function toggleIssueHelpType(
  values: string[],
  value: IssueHelpType,
): string[] {
  if (values.includes(value)) {
    return values.filter((item) => item !== value);
  }
  return [...values, value];
}
