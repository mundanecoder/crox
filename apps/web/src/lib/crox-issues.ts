import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type Issue = {
  id: string;
  source_issue_request_id: string | null;
  creator_user_id: string;
  approved_by_user_id: string | null;
  slug: string;
  title: string;
  description: string;
  topic: string;
  scope: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  evidence_note: string;
  status: "open" | "resolved" | "archived";
  created_at: string;
  updated_at: string;
};

export async function listIssues(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/issues", {
    getToken,
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Issues could not be loaded."));
  }

  return (await response.json()) as Issue[];
}
