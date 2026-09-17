import { croxApiErrorMessage, croxApiFetch } from "@/lib/crox-api";

type GetToken = () => Promise<string | null>;

export type CroxNotification = {
  id: string;
  notification_type:
    | "issue_request_submitted"
    | "issue_request_approved"
    | "issue_request_rejected"
    | "profile_followed"
    | "profile_contact_requested"
    | "user_suspended"
    | "user_banned"
    | "user_restored"
    | "reported_content_hidden"
    | "moderation_review_needed"
    | "moderator_access_assigned"
    | "moderator_invitation_received"
    | "moderator_invitation_accepted"
    | "moderator_invitation_reviewed";
  title: string;
  body: string;
  href: string | null;
  metadata_json: Record<string, unknown>;
  read_at: string | null;
  created_at: string;
};

export type NotificationPage = {
  items: CroxNotification[];
  unread_count: number;
  total: number;
  limit: number;
  offset: number;
};

export async function listNotifications(
  getToken: GetToken,
  params: { limit?: number; offset?: number } = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 20));
  searchParams.set("offset", String(params.offset ?? 0));

  const response = await croxApiFetch(`/api/v1/notifications?${searchParams}`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Notifications could not be loaded."),
    );
  }

  return (await response.json()) as NotificationPage;
}

export async function markNotificationRead(
  notificationId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/notifications/${notificationId}/read`, {
    method: "PATCH",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Notification could not be marked read."),
    );
  }

  return (await response.json()) as CroxNotification;
}

export async function markAllNotificationsRead(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/notifications/mark-all-read", {
    method: "POST",
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Notifications could not be marked read."),
    );
  }
}
