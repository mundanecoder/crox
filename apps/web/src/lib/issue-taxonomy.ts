export type IssueTopicOption = {
  label: string;
  value: string;
  icon: string;
  hint: string;
};

export const issueTopicOptions: IssueTopicOption[] = [
  {
    label: "Floods",
    value: "floods",
    icon: "material-symbols:flood-rounded",
    hint: "Flooding, drainage, embankments",
  },
  {
    label: "Education",
    value: "education",
    icon: "material-symbols:school-rounded",
    hint: "Schools, colleges, exams, access",
  },
  {
    label: "Health",
    value: "health",
    icon: "material-symbols:health-and-safety-rounded",
    hint: "Hospitals, clinics, medicine, care",
  },
  {
    label: "Water",
    value: "water",
    icon: "material-symbols:water-drop-rounded",
    hint: "Supply, drinking water, contamination",
  },
  {
    label: "Roads",
    value: "roads",
    icon: "material-symbols:add-road-rounded",
    hint: "Potholes, bridges, footpaths, traffic",
  },
  {
    label: "Sanitation",
    value: "sanitation",
    icon: "material-symbols:cleaning-services-rounded",
    hint: "Waste, sewage, public hygiene",
  },
  {
    label: "Safety",
    value: "safety",
    icon: "material-symbols:shield-person-rounded",
    hint: "Public safety, policing, hazards",
  },
  {
    label: "Governance",
    value: "governance",
    icon: "material-symbols:account-balance-rounded",
    hint: "Schemes, offices, records, services",
  },
  {
    label: "Jobs",
    value: "jobs",
    icon: "material-symbols:work-rounded",
    hint: "Employment, wages, recruitment",
  },
  {
    label: "Other",
    value: "other",
    icon: "material-symbols:category-rounded",
    hint: "Anything that does not fit above",
  },
];

export const issueScopeOptions = [
  {
    label: "Locality",
    hint: "A street, ward, village, or neighbourhood",
  },
  {
    label: "District",
    hint: "A city or district-level issue",
  },
  {
    label: "State",
    hint: "State-wide policy, service, or department issue",
  },
  {
    label: "India-wide",
    hint: "National issue or central authority matter",
  },
];

export function getIssueTopicOption(valueOrLabel: string | null | undefined) {
  const normalized = valueOrLabel?.trim().toLowerCase();
  return (
    issueTopicOptions.find(
      (option) =>
        option.value === normalized || option.label.toLowerCase() === normalized,
    ) ?? issueTopicOptions[1]
  );
}

export function normalizeCustomIssueTopic(value: string) {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}
