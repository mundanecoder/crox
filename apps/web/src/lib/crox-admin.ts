import {
  croxApiErrorMessage,
  croxApiFetch,
} from "@/lib/crox-api";
import type {
  CroxAccountStatus,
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
  created_at: string;
  updated_at: string;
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

export async function updateAdminUserRole(
  userId: string,
  platformRole: CroxPlatformRole,
  getToken: GetToken,
) {
  const response = await croxApiFetch(`/api/v1/admin/users/${userId}/platform-role`, {
    method: "PATCH",
    getToken,
    body: JSON.stringify({ platform_role: platformRole }),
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
