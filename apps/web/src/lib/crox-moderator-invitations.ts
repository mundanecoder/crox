import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";
import type { ModeratorInvitation } from "@/lib/crox-admin";

type GetToken = () => Promise<string | null>;

export type ModeratorInvitationAcceptPayload = {
  full_name: string;
  location: string;
  reason: string;
  experience: string;
  affiliation?: string | null;
  conflict_of_interest: string;
  agrees_evidence_rules: boolean;
  agrees_conflict_rules: boolean;
  agrees_audit_log: boolean;
  agrees_removal: boolean;
};

export async function getModeratorInvitation(token: string, getToken: GetToken) {
  const response = await croxApiFetch(`/api/v1/moderator-invitations/${token}`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Moderator invitation could not be loaded."),
    );
  }

  return (await response.json()) as ModeratorInvitation;
}

export async function acceptModeratorInvitation(
  token: string,
  payload: ModeratorInvitationAcceptPayload,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/moderator-invitations/${token}/accept`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Moderator invitation could not be accepted."),
    );
  }

  return (await response.json()) as ModeratorInvitation;
}
