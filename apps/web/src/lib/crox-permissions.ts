export type CroxPlatformRole = "normal_user" | "moderator" | "admin";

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
  state: string | null;
  district: string | null;
  age_group: string | null;
  preferred_languages: string[];
  interest_topics: string[];
  participation_intent: string | null;
  help_note: string | null;
  onboarding_completed_at: string | null;
  platform_role: CroxPlatformRole;
  permissions?: CroxPermission[];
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
  if (user.permissions) {
    return user.permissions.includes(permission);
  }
  return rolePermissions[user.platform_role].includes(permission);
}
