export type CroxPlatformRole = "normal_user" | "moderator" | "admin";
export type CroxProfileVisibility = "public" | "private";
export type CroxAccountStatus = "active" | "suspended" | "banned";

export type CroxPermission =
  | "issue:view"
  | "issue_request:create"
  | "issue_request:view_own"
  | "issue_request:view_queue"
  | "issue_request:review_issue_request"
  | "issue_request:assign_reviewer"
  | "moderation:view_queue"
  | "moderation:review_issue_request"
  | "admin:manage_roles"
  | "admin:view_audit";

export type CroxUser = {
  id: string;
  clerk_user_id: string;
  email: string | null;
  display_name: string | null;
  avatar_url: string | null;
  username: string | null;
  username_updated_at: string | null;
  state: string | null;
  district: string | null;
  age_group: string | null;
  preferred_languages: string[];
  interest_topics: string[];
  participation_intent: string | null;
  help_note: string | null;
  profile_visibility: CroxProfileVisibility;
  show_display_name_on_profile: boolean;
  show_email_on_profile: boolean;
  show_location_on_profile: boolean;
  show_languages_on_profile: boolean;
  show_topics_on_profile: boolean;
  show_participation_intent_on_profile: boolean;
  show_help_note_on_profile: boolean;
  onboarding_completed_at: string | null;
  article_19_comment_acknowledged_at: string | null;
  account_status: CroxAccountStatus;
  suspended_until: string | null;
  restriction_reason: string | null;
  restricted_at: string | null;
  video_upload_paused_until: string | null;
  video_upload_blocked_at: string | null;
  video_upload_restriction_reason: string | null;
  platform_role: CroxPlatformRole;
  permissions?: CroxPermission[];
  follower_count: number;
  following_count: number;
  created_at: string;
  updated_at: string;
};

const rolePermissions: Record<CroxPlatformRole, CroxPermission[]> = {
  normal_user: ["issue:view", "issue_request:create", "issue_request:view_own"],
  moderator: [
    "issue:view",
    "issue_request:create",
    "issue_request:view_own",
    "issue_request:view_queue",
    "issue_request:review_issue_request",
    "issue_request:assign_reviewer",
    "moderation:view_queue",
    "moderation:review_issue_request",
  ],
  admin: [
    "issue:view",
    "issue_request:create",
    "issue_request:view_own",
    "issue_request:view_queue",
    "issue_request:review_issue_request",
    "issue_request:assign_reviewer",
    "moderation:view_queue",
    "moderation:review_issue_request",
    "admin:manage_roles",
    "admin:view_audit",
  ],
};

export function can(user: CroxUser | null, permission: CroxPermission) {
  if (!user) return false;
  if (isCroxAccountRestricted(user)) return false;
  if (user.permissions) {
    return user.permissions.includes(permission);
  }
  return rolePermissions[user.platform_role].includes(permission);
}

export function isCroxAccountRestricted(
  user: Pick<CroxUser, "account_status" | "suspended_until"> | null,
) {
  if (!user) return false;
  if (user.account_status === "banned") return true;
  if (user.account_status !== "suspended") return false;
  if (!user.suspended_until) return true;
  return new Date(user.suspended_until).getTime() > Date.now();
}

export function croxPublicDisplayName(
  user: Pick<
    CroxUser,
    "display_name" | "id" | "show_display_name_on_profile" | "username"
  > | null,
  fallback = "Crox user",
) {
  if (!user) return fallback;
  if (user.show_display_name_on_profile && user.display_name) {
    return user.display_name;
  }
  return user.username ?? `user-${user.id.slice(0, 8)}`;
}
