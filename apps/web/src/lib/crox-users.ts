import { croxApiErrorMessage, croxPublicApiFetch } from "@/lib/crox-api";

export type PublicUserProfile = {
  id: string;
  handle: string;
  display_name: string;
  avatar_url: string | null;
  username: string | null;
  state: string | null;
  district: string | null;
  preferred_languages: string[];
  interest_topics: string[];
  participation_intent: string | null;
  help_note: string | null;
  platform_role: "normal_user" | "moderator" | "admin";
  issue_count: number;
  comment_count: number;
  created_at: string;
  onboarding_completed_at: string | null;
};

export async function getPublicUserProfile(handle: string) {
  const response = await croxPublicApiFetch(`/api/v1/users/profiles/${handle}`, {
    cache: "no-store",
  });

  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Profile could not be loaded."),
    );
  }

  return (await response.json()) as PublicUserProfile;
}
