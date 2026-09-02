import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";
import type { CroxProfileVisibility, CroxUser } from "@/lib/crox-permissions";

type GetToken = () => Promise<string | null>;

export type UserSettingsPayload = {
  username: string | null;
  profile_visibility: CroxProfileVisibility;
  show_display_name_on_profile: boolean;
  show_email_on_profile: boolean;
  show_location_on_profile: boolean;
  show_languages_on_profile: boolean;
  show_topics_on_profile: boolean;
  show_participation_intent_on_profile: boolean;
  show_help_note_on_profile: boolean;
};

export async function updateCurrentUserSettings(
  payload: UserSettingsPayload,
  getToken: GetToken,
) {
  const response = await croxApiFetch("/api/v1/users/me/settings", {
    method: "PUT",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Settings could not be saved."),
    );
  }

  return (await response.json()) as CroxUser;
}
