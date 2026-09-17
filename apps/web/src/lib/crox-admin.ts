import {
  croxApiErrorMessage,
  croxApiFetch,
} from "@/lib/crox-api";
import type {
  CroxAccountStatus,
  CroxModeratorAssignment,
  CroxPlatformRole,
} from "@/lib/crox-permissions";

type GetToken = () => Promise<string | null>;

export type AdminUser = {
  id: string;
  email: string | null;
  display_name: string | null;
  username: string | null;
  platform_role: CroxPlatformRole;
  account_status: CroxAccountStatus;
  suspended_until: string | null;
  restriction_reason: string | null;
  restriction_note: string | null;
  restricted_by_user_id: string | null;
  restricted_at: string | null;
  onboarding_completed_at: string | null;
  active_capabilities: string[];
  active_capability_grants: AdminUserCapabilityGrant[];
  moderator_assignments?: CroxModeratorAssignment[];
  created_at: string;
  updated_at: string;
};

export type AdminUserCapabilityGrant = {
  id: string;
  capability: string;
  scope_type: "global" | "state" | "district" | "issue";
  state: string | null;
  district: string | null;
  issue_id: string | null;
  reason: string;
  expires_at: string | null;
  created_at: string;
};

export type AdminUserPage = {
  items: AdminUser[];
  total: number;
  limit: number;
  offset: number;
};

export type AdminUserRestrictionHistoryItem = {
  id: string;
  event_type: string;
  actor_user_id: string;
  actor_display_name: string | null;
  actor_email: string | null;
  target_user_id: string | null;
  old_account_status: string | null;
  new_account_status: string | null;
  old_suspended_until: string | null;
  suspended_until: string | null;
  reason: string | null;
  internal_note: string | null;
  created_at: string;
};

export type AdminUserListParams = {
  accountStatus?: CroxAccountStatus;
  limit?: number;
  offset?: number;
  platformRole?: CroxPlatformRole;
  search?: string;
};

export type RoleCatalogItem = {
  role: CroxPlatformRole;
  permissions: string[];
};

export type ModeratorInvitationStatus =
  | "pending"
  | "accepted_pending_review"
  | "approved"
  | "rejected"
  | "cancelled";

export type ModeratorAction = "create_issue_requests" | "review_issue_requests";

export type ModeratorInvitation = {
  id: string;
  token: string;
  email: string;
  invited_user_id: string | null;
  invited_by_admin_id: string;
  state: string;
  district: string | null;
  topics: string[];
  allowed_actions: ModeratorAction[];
  invitation_reason: string;
  admin_note: string | null;
  status: ModeratorInvitationStatus;
  expires_at: string | null;
  accepted_by_user_id: string | null;
  accepted_at: string | null;
  acceptance_full_name: string | null;
  acceptance_location: string | null;
  acceptance_reason: string | null;
  acceptance_experience: string | null;
  acceptance_affiliation: string | null;
  conflict_of_interest: string | null;
  reviewed_by_admin_id: string | null;
  reviewed_at: string | null;
  review_reason: string | null;
  created_at: string;
  updated_at: string;
};

export async function listAdminUsers(
  getToken: GetToken,
  params: AdminUserListParams = {},
) {
  const searchParams = new URLSearchParams();
  searchParams.set("limit", String(params.limit ?? 25));
  searchParams.set("offset", String(params.offset ?? 0));

  if (params.search?.trim()) {
    searchParams.set("search", params.search.trim());
  }

  if (params.platformRole) {
    searchParams.set("platform_role", params.platformRole);
  }

  if (params.accountStatus) {
    searchParams.set("account_status", params.accountStatus);
  }

  const response = await croxApiFetch(`/api/v1/admin/users?${searchParams}`, {
    getToken,
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Users could not be loaded."));
  }

  return (await response.json()) as AdminUserPage;
}

export async function listAdminUserRestrictionHistory(
  userId: string,
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/admin/users/${userId}/restriction-history`,
    { getToken },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(
        response,
        "Restriction history could not be loaded.",
      ),
    );
  }

  return (await response.json()) as AdminUserRestrictionHistoryItem[];
}

export async function listRoleCatalog(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/admin/roles", { getToken });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Roles could not be loaded."));
  }

  return (await response.json()) as RoleCatalogItem[];
}

export async function listModeratorInvitations(getToken: GetToken) {
  const response = await croxApiFetch("/api/v1/admin/moderator-invitations", {
    getToken,
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Moderator invitations could not be loaded."),
    );
  }

  return (await response.json()) as ModeratorInvitation[];
}

export async function createModeratorInvitation(
  payload: {
    email: string;
    state: string;
    district?: string | null;
    topics: string[];
    allowed_actions: ModeratorAction[];
    invitation_reason: string;
    admin_note?: string | null;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch("/api/v1/admin/moderator-invitations", {
    method: "POST",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Moderator invitation could not be sent."),
    );
  }

  return (await response.json()) as ModeratorInvitation;
}

export async function reviewModeratorInvitation(
  invitationId: string,
  payload: {
    status: Extract<ModeratorInvitationStatus, "approved" | "rejected" | "cancelled">;
    review_reason: string;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/admin/moderator-invitations/${invitationId}/review`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Moderator invitation could not be reviewed."),
    );
  }

  return (await response.json()) as ModeratorInvitation;
}

export async function updateAdminUserRole(
  userId: string,
  payload:
    | CroxPlatformRole
    | {
        platform_role: CroxPlatformRole;
        state?: string | null;
        district?: string | null;
        topics?: string[];
        allowed_actions?: ModeratorAction[];
        reason?: string | null;
        expires_at?: string | null;
      },
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/admin/users/${userId}/platform-role`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify(
      typeof payload === "string" ? { platform_role: payload } : payload,
    ),
  });

  if (!response.ok) {
    throw new Error(await croxApiErrorMessage(response, "Role could not be updated."));
  }

  return (await response.json()) as AdminUser;
}

export type AdminUserRestrictionPayload = {
  account_status: CroxAccountStatus;
  reason: string;
  suspended_until?: string | null;
  internal_note?: string | null;
};

export async function updateAdminUserRestriction(
  userId: string,
  payload: AdminUserRestrictionPayload,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/admin/users/${userId}/restriction`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Account restriction could not be updated."),
    );
  }

  return (await response.json()) as AdminUser;
}

export async function updateAdminUserClipUploadAccess(
  userId: string,
  payload: {
    enabled: boolean;
    reason: string;
    expires_at?: string | null;
    scope_type?: "global" | "state" | "district" | "issue";
    state?: string | null;
    district?: string | null;
    issue_id?: string | null;
  },
  getToken: GetToken,
) {
  const response = await croxApiFetch(
    `/api/v1/admin/users/${userId}/clip-upload-access`,
    {
      method: "PATCH",
      getToken,
      body: JSON.stringify(payload),
    },
  );

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Clip upload access could not be updated."),
    );
  }

  return (await response.json()) as AdminUser;
}

export async function updateRolePermissions(
  role: CroxPlatformRole,
  permissions: string[],
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/admin/roles/${role}/permissions`, {
    method: "PUT",
    getToken,
    body: JSON.stringify({ permissions }),
  });

  if (!response.ok) {
    throw new Error(
      await croxApiErrorMessage(response, "Role permissions could not be updated."),
    );
  }

  return (await response.json()) as RoleCatalogItem;
}
