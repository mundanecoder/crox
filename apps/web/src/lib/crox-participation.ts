import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type ParticipationTrustLevel = "new" | "standard" | "trusted" | "restricted";
export type ParticipationAllowanceMode = "disabled" | "observe" | "enforce";

export type ParticipationAllowance = {
  category: "comment" | "issue_request" | "evidence" | "report" | "support";
  label: string;
  mode: ParticipationAllowanceMode;
  available_units: number;
  available_credits: number;
  base_capacity_units: number;
  refill_units: number;
  refill_period_seconds: number;
  action_cost_units: number;
  next_whole_credit_at: string | null;
};

export type ParticipationSummary = {
  trust_level: ParticipationTrustLevel;
  policy_version: string;
  allowances: ParticipationAllowance[];
  server_time: string;
};

export async function getMyParticipationSummary(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/participation/me", { getToken });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Your credits could not be loaded."),
    );
  }

  return (await response.json()) as ParticipationSummary;
}