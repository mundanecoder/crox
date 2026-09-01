import {
  croxApiErrorMessage,
  croxApiFetch,
  croxPublicApiFetch,
} from "@/lib/crox-api";
import type { CroxProfileVisibility, CroxUser } from "@/lib/crox-permissions";

type GetToken = () => Promise<string | null>;

export type PublicUserProfile = {
  id: string;
  handle: string;
  display_name: string;
  avatar_url: string | null;
  username: string | null;
  email: string | null;
  state: string | null;
  district: string | null;
  preferred_languages: string[];
  interest_topics: string[];
  participation_intent: string | null;
  help_note: string | null;
  profile_visibility: CroxProfileVisibility;
  platform_role: "normal_user" | "moderator" | "admin";
  issue_count: number;
  comment_count: number;
  follower_count: number;
  following_count: number;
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

export async function acknowledgeArticle19CommentRules(getToken: GetToken) {
  const response = await croxApiFetch(
    "/api/v1/users/me/article-19-comment-acknowledgement",
    {
      method: "PUT",
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(
        response,
        "Comment acknowledgement could not be saved.",
      ),
    );
  }

  return (await response.json()) as CroxUser;
}
