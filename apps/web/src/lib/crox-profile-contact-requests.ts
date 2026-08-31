import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type ProfileContactRequest = {
  id: string;
  requester_user_id: string;
  recipient_user_id: string;
  requester_handle: string;
  requester_display_name: string;
  requester_avatar_url: string | null;
  status: "pending" | "accepted" | "declined";
  message: string | null;
  created_at: string;
  updated_at: string;
};

export type ProfileContactRequestPage = {
  items: ProfileContactRequest[];
  total: number;
  limit: number;
  offset: number;
};

export async function createProfileContactRequest(
  handle: string,
  payload: { message?: string | null },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/users/profiles/${encodeURIComponent(handle)}/contact-requests`,
    {
      method: "POST",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Contact request could not be sent."),
    );
  }

  return (await response.json()) as ProfileContactRequest;
}

export async function listMyProfileContactRequests(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 20));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(
    `/api/v1/users/me/contact-requests?${searchParams}`,
    { getToken },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Contact requests could not be loaded."),
    );
  }

  return (await response.json()) as ProfileContactRequestPage;
}
