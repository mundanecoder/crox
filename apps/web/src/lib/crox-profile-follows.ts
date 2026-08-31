import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type ProfileRelationship = {
  handle: string;
  is_following: boolean;
  follower_count: number;
  following_count: number;
};

export async function getProfileRelationship(handle: string, getToken: GetToken) {
  const response = await croxApiFetch(
    `/api/v1/users/profiles/${encodeURIComponent(handle)}/relationship`,
    { getToken },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Profile relationship could not be loaded."),
    );
  }

  return (await response.json()) as ProfileRelationship;
}

export async function followProfile(handle: string, getToken: GetToken) {
  const response = await croxApiFetch(
    `/api/v1/users/profiles/${encodeURIComponent(handle)}/follow`,
    {
      method: "POST",
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Profile could not be followed."));
  }

  return (await response.json()) as ProfileRelationship;
}

export async function unfollowProfile(handle: string, getToken: GetToken) {
  const response = await croxApiFetch(
    `/api/v1/users/profiles/${encodeURIComponent(handle)}/follow`,
    {
      method: "DELETE",
      getToken,
    },
  );

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Profile could not be unfollowed."));
  }

  return (await response.json()) as ProfileRelationship;
}
