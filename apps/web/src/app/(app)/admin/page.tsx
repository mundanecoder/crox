"use client";

import { useAuth } from "@clerk/nextjs";
import { Icon } from "@iconify/react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { TableBodySkeleton } from "@/components/app/loading-skeletons";
import { Button } from "@/components/ui/button";
import { useCurrentCroxUser } from "@/hooks/current-crox-user-provider";
import {
  createModeratorInvitation,
  listAdminUserRestrictionHistory,
  listAdminUsers,
  listModeratorInvitations,
  listRoleCatalog,
  reviewModeratorInvitation,
  updateAdminUserClipUploadAccess,
  updateAdminUserRole,
  updateAdminUserRestriction,
  updateRolePermissions,
  type AdminUser,
  type AdminUserRestrictionHistoryItem,
  type ModeratorAction,
  type ModeratorInvitation,
  type RoleCatalogItem,
} from "@/lib/crox-admin";
import {
  can,
  type CroxAccountStatus,
  type CroxPlatformRole,
} from "@/lib/crox-permissions";
import { listPublicIssues, type Issue } from "@/lib/crox-issues";
import { indianStateOptions } from "@/lib/india-states";
import { issueTopicOptions } from "@/lib/issue-taxonomy";
import { cn } from "@/lib/utils";

const roleLabels = {
  normal_user: "Normal user",
  moderator: "Moderator",
  super_moderator: "Super moderator",
  admin: "Admin",
  super_admin: "Super admin",
} satisfies Record<CroxPlatformRole, string>;

const roleDescriptions = {
  normal_user: "Default account access.",
  moderator: "Scoped issue creation access.",
  super_moderator: "Scoped review and moderation access.",
  admin: "Platform operations and role management.",
  super_admin: "Full platform governance access.",
} satisfies Record<CroxPlatformRole, string>;

const roleTone = {
  normal_user: "bg-muted text-muted-foreground ring-border/25",
  moderator: "bg-brand/10 text-brand ring-brand/20",
  super_moderator: "bg-sky-500/10 text-sky-700 ring-sky-500/20 dark:text-sky-300",
  admin: "bg-amber-500/10 text-amber-700 ring-amber-500/20 dark:text-amber-300",
  super_admin: "bg-rose-500/10 text-rose-700 ring-rose-500/20 dark:text-rose-300",
} satisfies Record<CroxPlatformRole, string>;

const accountStatusLabels = {
  active: "Active",
  suspended: "Suspended",
  banned: "Banned",
} satisfies Record<CroxAccountStatus, string>;

const accountStatusTone = {
  active: "bg-brand/10 text-brand ring-brand/20",
  suspended: "bg-amber-500/10 text-amber-700 ring-amber-500/20 dark:text-amber-300",
  banned: "bg-destructive/10 text-destructive ring-destructive/20",
} satisfies Record<CroxAccountStatus, string>;

type RestrictionDraft = {
  user: AdminUser;
  accountStatus: CroxAccountStatus;
  duration: "24h" | "7d" | "30d" | "custom";
  suspendedUntil: string;
  reason: string;
  internalNote: string;
};

type ClipGrantScopeType = "global" | "state" | "district" | "issue";

type ClipGrantDraft = {
  user: AdminUser;
  scopeType: ClipGrantScopeType;
  state: string;
  district: string;
  issueId: string;
  expiresAt: string;
  reason: string;
};

type RestrictionHistoryState = {
  user: AdminUser;
  items: AdminUserRestrictionHistoryItem[];
  isLoading: boolean;
  error: string | null;
};

type ModeratorInviteDraft = {
  email: string;
  state: string;
  district: string;
  topics: string[];
  allowedActions: ModeratorAction[];
  invitationReason: string;
  adminNote: string;
};

type ModeratorRoleAssignmentDraft = {
  user: AdminUser;
  platformRole: Extract<CroxPlatformRole, "moderator" | "super_moderator">;
  state: string;
  district: string;
  topics: string[];
  allowedActions: ModeratorAction[];
  expiresAt: string;
  reason: string;
};

const permissionLabels: Record<string, string> = {
  "admin:manage_roles": "Manage roles",
  "admin:view_audit": "View audit trail",
  "issue:view": "View issues",
  "issue_request:auto_approve": "Auto-approve room request",
  "issue_request:create": "Create room request",
  "issue_request:assign_reviewer": "Assign reviewer",
  "issue_request:review_issue_request": "Review room request",
  "issue_request:view_own": "View own requests",
  "issue_request:view_queue": "View request queue",
  "moderation:review_issue_request": "Moderate room request",
  "moderation:view_queue": "View moderation queue",
};

const editablePermissionIds = new Set(Object.keys(permissionLabels));

const moderatorActionLabels: Record<ModeratorAction, string> = {
  create_issue_requests: "Create room requests",
  review_issue_requests: "Review room requests",
};

export default function AdminPage() {
  const { getToken } = useAuth();
  const { user, isLoading: isUserLoading } = useCurrentCroxUser();
  const canManageRoles = can(user, "admin:manage_roles");
  const [userPage, setUserPage] = useState({
    items: [] as AdminUser[],
    total: 0,
    limit: 25,
    offset: 0,
  });
  const [roleCatalog, setRoleCatalog] = useState<RoleCatalogItem[]>([]);
  const [moderatorInvitations, setModeratorInvitations] = useState<
    ModeratorInvitation[]
  >([]);
  const [issueRooms, setIssueRooms] = useState<Issue[]>([]);
  const [moderatorInviteDraft, setModeratorInviteDraft] =
    useState<ModeratorInviteDraft>({
      email: "",
      state: "Assam",
      district: "",
      topics: [],
      allowedActions: ["create_issue_requests"],
      invitationReason: "",
      adminNote: "",
    });
  const [isCreatingModeratorInvite, setIsCreatingModeratorInvite] = useState(false);
  const [reviewingModeratorInviteId, setReviewingModeratorInviteId] =
    useState<string | null>(null);
  const [isLoadingAdminData, setIsLoadingAdminData] = useState(false);
  const [actionUserId, setActionUserId] = useState<string | null>(null);
  const [userSearch, setUserSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<"all" | CroxPlatformRole>("all");
  const [accountStatusFilter, setAccountStatusFilter] = useState<
    "all" | CroxAccountStatus
  >("all");
  const [savingPermissionRole, setSavingPermissionRole] =
    useState<CroxPlatformRole | null>(null);
  const [restrictionDraft, setRestrictionDraft] =
    useState<RestrictionDraft | null>(null);
  const [clipGrantDraft, setClipGrantDraft] = useState<ClipGrantDraft | null>(null);
  const [moderatorRoleDraft, setModeratorRoleDraft] =
    useState<ModeratorRoleAssignmentDraft | null>(null);
  const [restrictionHistory, setRestrictionHistory] =
    useState<RestrictionHistoryState | null>(null);
  const [isSavingRestriction, setIsSavingRestriction] = useState(false);
  const [isSavingClipGrant, setIsSavingClipGrant] = useState(false);
  const [isSavingModeratorRole, setIsSavingModeratorRole] = useState(false);
  const [permissionDrafts, setPermissionDrafts] = useState<
    Record<CroxPlatformRole, string[]>
  >({
    normal_user: [],
    moderator: [],
    super_moderator: [],
    admin: [],
    super_admin: [],
  });
  const [isPermissionMatrixExpanded, setIsPermissionMatrixExpanded] =
    useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const users = userPage.items;

  const loadAdminData = useCallback(async (nextOffset: number) => {
    if (!canManageRoles) return;

    setIsLoadingAdminData(true);
    setErrorMessage(null);

    try {
      const [
        nextUserPage,
        nextRoleCatalog,
        nextModeratorInvitations,
        nextIssueRooms,
      ] = await Promise.all([
        listAdminUsers(getToken, {
          limit: userPage.limit,
          offset: nextOffset,
          accountStatus:
            accountStatusFilter === "all" ? undefined : accountStatusFilter,
          platformRole: roleFilter === "all" ? undefined : roleFilter,
          search: userSearch,
        }),
        listRoleCatalog(getToken),
        listModeratorInvitations(getToken),
        listPublicIssues(),
      ]);
      setUserPage(nextUserPage);
      setRoleCatalog(nextRoleCatalog);
      setModeratorInvitations(nextModeratorInvitations);
      setIssueRooms(nextIssueRooms);
      setPermissionDrafts(roleCatalogToDrafts(nextRoleCatalog));
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Admin data could not be loaded.",
      );
    } finally {
      setIsLoadingAdminData(false);
    }
  }, [
    canManageRoles,
    accountStatusFilter,
    getToken,
    roleFilter,
    userPage.limit,
    userSearch,
  ]);

  useEffect(() => {
    if (!canManageRoles) return;

    const timeoutId = window.setTimeout(() => {
      void loadAdminData(0);
    }, 300);

    return () => window.clearTimeout(timeoutId);
  }, [canManageRoles, loadAdminData]);

  const roleCounts = useMemo(() => {
    return users.reduce(
      (counts, adminUser) => {
        counts[adminUser.platform_role] += 1;
        return counts;
      },
      {
        normal_user: 0,
        moderator: 0,
        super_moderator: 0,
        admin: 0,
        super_admin: 0,
      } satisfies Record<CroxPlatformRole, number>,
    );
  }, [users]);

  const pageStart = userPage.total === 0 ? 0 : userPage.offset + 1;
  const pageEnd = Math.min(userPage.total, userPage.offset + users.length);
  const canGoPrevious = userPage.offset > 0;
  const canGoNext = userPage.offset + userPage.limit < userPage.total;

  const permissionRows = useMemo(() => {
    return Object.keys(permissionLabels).sort((a, b) =>
      permissionLabel(a).localeCompare(permissionLabel(b)),
    );
  }, []);

  const changedRoles = useMemo(() => {
    return new Set(
      (Object.keys(roleLabels) as CroxPlatformRole[]).filter((role) => {
        const savedPermissions =
          roleCatalog
            .find((item) => item.role === role)
            ?.permissions.filter(isEditablePermission) ?? [];
        return !samePermissionSet(savedPermissions, permissionDrafts[role]);
      }),
    );
  }, [permissionDrafts, roleCatalog]);

  async function changeRole(adminUser: AdminUser, nextRole: CroxPlatformRole) {
    if (adminUser.platform_role === nextRole) return;
    if (nextRole === "moderator" || nextRole === "super_moderator") {
      openModeratorRoleDialog(adminUser, nextRole);
      return;
    }

    setActionUserId(adminUser.id);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedUser = await updateAdminUserRole(adminUser.id, nextRole, getToken);
      setUserPage((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }));
      setStatusMessage(`Updated ${displayUserName(updatedUser)} to ${roleLabels[nextRole]}.`);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Role could not be updated.",
      );
    } finally {
      setActionUserId(null);
    }
  }

  function openModeratorRoleDialog(
    adminUser: AdminUser,
    platformRole: Extract<CroxPlatformRole, "moderator" | "super_moderator">,
  ) {
    const currentAssignment = adminUser.moderator_assignments?.[0];
    setModeratorRoleDraft({
      user: adminUser,
      platformRole,
      state: currentAssignment?.state || "Assam",
      district: currentAssignment?.district || "",
      topics: currentAssignment?.topics ?? [],
      allowedActions: (currentAssignment?.allowed_actions as ModeratorAction[]) ?? [
        "create_issue_requests",
      ],
      expiresAt: "",
      reason: "",
    });
  }

  async function saveModeratorRoleAssignment() {
    if (!moderatorRoleDraft) return;
    const state = moderatorRoleDraft.state.trim();
    const reason = moderatorRoleDraft.reason.trim();
    if (!state || reason.length < 5) {
      setErrorMessage("Choose a state and add a reason for moderator access.");
      return;
    }
    if (moderatorRoleDraft.allowedActions.length === 0) {
      setErrorMessage("Choose at least one moderator action.");
      return;
    }

    setIsSavingModeratorRole(true);
    setActionUserId(moderatorRoleDraft.user.id);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const updatedUser = await updateAdminUserRole(
        moderatorRoleDraft.user.id,
        {
          platform_role: moderatorRoleDraft.platformRole,
          state,
          district: moderatorRoleDraft.district.trim() || null,
          topics: moderatorRoleDraft.topics,
          allowed_actions: moderatorRoleDraft.allowedActions,
          expires_at: moderatorRoleDraft.expiresAt
            ? new Date(moderatorRoleDraft.expiresAt).toISOString()
            : null,
          reason,
        },
        getToken,
      );
      setUserPage((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }));
      setModeratorRoleDraft(null);
      setStatusMessage(
        `Assigned ${roleLabels[moderatorRoleDraft.platformRole]} access for ${displayUserName(updatedUser)}.`,
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Moderator access could not be assigned.",
      );
    } finally {
      setIsSavingModeratorRole(false);
      setActionUserId(null);
    }
  }

  function togglePermission(role: CroxPlatformRole, permission: string) {
    if (isLockedPermission(role, permission) || savingPermissionRole) return;

    setPermissionDrafts((current) => {
      const currentPermissions = new Set(current[role]);
      if (currentPermissions.has(permission)) {
        currentPermissions.delete(permission);
      } else {
        currentPermissions.add(permission);
      }
      return {
        ...current,
        [role]: Array.from(currentPermissions).sort(),
      };
    });
  }

  function resetRolePermissions(role: CroxPlatformRole) {
    const savedPermissions =
      roleCatalog
        .find((item) => item.role === role)
        ?.permissions.filter(isEditablePermission) ?? [];
    setPermissionDrafts((current) => ({
      ...current,
      [role]: [...savedPermissions],
    }));
  }

  async function saveRolePermissions(role: CroxPlatformRole) {
    setSavingPermissionRole(role);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedRole = await updateRolePermissions(
        role,
        permissionDrafts[role].filter(isEditablePermission),
        getToken,
      );
      setRoleCatalog((current) =>
        current.map((item) => (item.role === updatedRole.role ? updatedRole : item)),
      );
      setPermissionDrafts((current) => ({
        ...current,
        [role]: updatedRole.permissions,
      }));
      setStatusMessage(`Updated access for ${roleLabels[role]}.`);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Role permissions could not be updated.",
      );
    } finally {
      setSavingPermissionRole(null);
    }
  }

  async function createModeratorInvite() {
    const email = moderatorInviteDraft.email.trim();
    const state = moderatorInviteDraft.state.trim();
    const reason = moderatorInviteDraft.invitationReason.trim();
    if (!email || !state || reason.length < 5) {
      setErrorMessage("Add the user's account email, assigned state, and invite reason.");
      return;
    }
    if (moderatorInviteDraft.allowedActions.length === 0) {
      setErrorMessage("Choose at least one moderator action for this invite.");
      return;
    }

    setIsCreatingModeratorInvite(true);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const invitation = await createModeratorInvitation(
        {
          email,
          state,
          district: moderatorInviteDraft.district.trim() || null,
          topics: moderatorInviteDraft.topics,
          allowed_actions: moderatorInviteDraft.allowedActions,
          invitation_reason: reason,
          admin_note: moderatorInviteDraft.adminNote.trim() || null,
        },
        getToken,
      );
      setModeratorInvitations((current) => [invitation, ...current]);
      setModeratorInviteDraft({
        email: "",
        state: "Assam",
        district: "",
        topics: [],
        allowedActions: ["create_issue_requests"],
        invitationReason: "",
        adminNote: "",
      });
      setStatusMessage("Moderator invite sent in app.");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Moderator invite could not be created.",
      );
    } finally {
      setIsCreatingModeratorInvite(false);
    }
  }

  async function reviewModeratorInvite(
    invitation: ModeratorInvitation,
    status: "approved" | "rejected" | "cancelled",
  ) {
    const reason =
      status === "approved"
        ? "Approved for assigned moderator scope."
        : status === "rejected"
          ? "Not approved for moderator access."
          : "Moderator invitation cancelled.";
    setReviewingModeratorInviteId(invitation.id);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const updatedInvitation = await reviewModeratorInvitation(
        invitation.id,
        { status, review_reason: reason },
        getToken,
      );
      setModeratorInvitations((current) =>
        current.map((item) =>
          item.id === updatedInvitation.id ? updatedInvitation : item,
        ),
      );
      setStatusMessage(`Moderator invitation ${status.replace("_", " ")}.`);
      await loadAdminData(userPage.offset);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "Moderator invitation could not be reviewed.",
      );
    } finally {
      setReviewingModeratorInviteId(null);
    }
  }

  function openRestrictionDialog(
    adminUser: AdminUser,
    accountStatus: CroxAccountStatus,
  ) {
    setErrorMessage(null);
    setStatusMessage(null);
    setRestrictionDraft({
      user: adminUser,
      accountStatus,
      duration: accountStatus === "suspended" ? "7d" : "24h",
      suspendedUntil:
        accountStatus === "suspended" ? toDatetimeLocalValue(addDays(7)) : "",
      reason: "",
      internalNote: "",
    });
  }

  async function saveUserRestriction() {
    if (!restrictionDraft) return;

    const reason = restrictionDraft.reason.trim();
    if (reason.length < 5) {
      setErrorMessage("Add a clear reason before changing account status.");
      return;
    }

    const suspendedUntil =
      restrictionDraft.accountStatus === "suspended"
        ? restrictionDraft.duration === "custom"
          ? restrictionDraft.suspendedUntil
          : toDatetimeLocalValue(durationToDate(restrictionDraft.duration))
        : null;

    if (restrictionDraft.accountStatus === "suspended" && !suspendedUntil) {
      setErrorMessage("Choose when the suspension should end.");
      return;
    }

    setIsSavingRestriction(true);
    setActionUserId(restrictionDraft.user.id);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const updatedUser = await updateAdminUserRestriction(
        restrictionDraft.user.id,
        {
          account_status: restrictionDraft.accountStatus,
          reason,
          suspended_until: suspendedUntil
            ? new Date(suspendedUntil).toISOString()
            : null,
          internal_note: restrictionDraft.internalNote.trim() || null,
        },
        getToken,
      );
      setUserPage((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }));
      setRestrictionDraft(null);
      setStatusMessage(
        `${displayUserName(updatedUser)} is now ${
          accountStatusLabels[updatedUser.account_status]
        }.`,
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Account restriction could not be updated.",
      );
    } finally {
      setIsSavingRestriction(false);
      setActionUserId(null);
    }
  }

  function openClipGrantDialog(adminUser: AdminUser) {
    setClipGrantDraft({
      user: adminUser,
      scopeType: "state",
      state: "",
      district: "",
      issueId: "",
      expiresAt: "",
      reason: "Trusted contributor can upload issue clips.",
    });
  }

  async function updateClipUploadAccess(adminUser: AdminUser, enabled: boolean) {
    setActionUserId(adminUser.id);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const updatedUser = await updateAdminUserClipUploadAccess(
        adminUser.id,
        {
          enabled,
          reason: enabled
            ? "Trusted contributor can upload issue clips."
            : "Clip upload access revoked by admin.",
          expires_at: null,
        },
        getToken,
      );
      setUserPage((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }));
      setStatusMessage(
        `${enabled ? "Granted" : "Revoked"} clip upload access for ${displayUserName(updatedUser)}.`,
      );
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Clip upload access could not be updated.",
      );
    } finally {
      setActionUserId(null);
    }
  }

  async function saveClipGrant() {
    if (!clipGrantDraft) return;

    setIsSavingClipGrant(true);
    setActionUserId(clipGrantDraft.user.id);
    setErrorMessage(null);
    setStatusMessage(null);
    try {
      const updatedUser = await updateAdminUserClipUploadAccess(
        clipGrantDraft.user.id,
        {
          enabled: true,
          reason: clipGrantDraft.reason,
          expires_at: clipGrantDraft.expiresAt
            ? new Date(clipGrantDraft.expiresAt).toISOString()
            : null,
          scope_type: clipGrantDraft.scopeType,
          state:
            clipGrantDraft.scopeType === "state" ||
            clipGrantDraft.scopeType === "district"
              ? clipGrantDraft.state
              : null,
          district:
            clipGrantDraft.scopeType === "district" ? clipGrantDraft.district : null,
          issue_id: clipGrantDraft.scopeType === "issue" ? clipGrantDraft.issueId : null,
        },
        getToken,
      );
      setUserPage((current) => ({
        ...current,
        items: current.items.map((item) =>
          item.id === updatedUser.id ? updatedUser : item,
        ),
      }));
      setClipGrantDraft(null);
      setStatusMessage(`Granted scoped clip upload access for ${displayUserName(updatedUser)}.`);
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Clip upload access could not be updated.",
      );
    } finally {
      setIsSavingClipGrant(false);
      setActionUserId(null);
    }
  }

  async function openRestrictionHistory(adminUser: AdminUser) {
    setRestrictionHistory({
      user: adminUser,
      items: [],
      isLoading: true,
      error: null,
    });

    try {
      const items = await listAdminUserRestrictionHistory(adminUser.id, getToken);
      setRestrictionHistory({
        user: adminUser,
        items,
        isLoading: false,
        error: null,
      });
    } catch (error) {
      setRestrictionHistory({
        user: adminUser,
        items: [],
        isLoading: false,
        error:
          error instanceof Error
            ? error.message
            : "Restriction history could not be loaded.",
      });
    }
  }

  return (
    <>
      <header className="sticky top-0 z-20 border-b border-border/35 bg-background/88 px-4 py-4 backdrop-blur-xl dark:border-white/8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">Admin</p>
            <h1 className="mt-1 font-serif text-2xl font-semibold">
              Manage roles and permissions.
            </h1>
          </div>
          {canManageRoles ? (
            <Button
              size="sm"
              variant="secondary"
              onClick={() => void loadAdminData(userPage.offset)}
            >
              <Icon icon="material-symbols:refresh-rounded" className="size-4" aria-hidden="true" />
              Refresh
            </Button>
          ) : null}
        </div>
      </header>

      <section className="space-y-5 px-4 py-5 pb-24">
        {isUserLoading ? (
          <StatusPanel icon="material-symbols:progress-activity" title="Loading permissions" />
        ) : null}

        {!isUserLoading && !canManageRoles ? (
          <StatusPanel
            icon="material-symbols:lock-rounded"
            title="You do not have admin access."
          />
        ) : null}

        {canManageRoles ? (
          <>
            {errorMessage ? (
              <div className="rounded-xl bg-destructive/10 p-4 ring-1 ring-destructive/20">
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm font-semibold text-destructive">{errorMessage}</p>
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    onClick={() => void loadAdminData(userPage.offset)}
                  >
                    Retry
                  </Button>
                </div>
              </div>
            ) : null}

            {statusMessage ? (
              <p className="rounded-xl bg-brand/10 px-4 py-3 text-sm font-semibold text-brand ring-1 ring-brand/20">
                {statusMessage}
              </p>
            ) : null}

            <div className="grid gap-2 sm:grid-cols-3">
              {(Object.keys(roleLabels) as CroxPlatformRole[]).map((role) => (
                <RoleCountCard key={role} role={role} value={roleCounts[role]} />
              ))}
            </div>

            <section className="rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Role access</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Toggle `issue_request:create` for normal users to open or pause public room requests.
                  </p>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => setIsPermissionMatrixExpanded(true)}
                  className="cursor-pointer"
                >
                  <Icon icon="material-symbols:open-in-full-rounded" className="size-4" aria-hidden="true" />
                  Expand
                </Button>
              </div>
              <RolePermissionMatrix
                changedRoles={changedRoles}
                permissionDrafts={permissionDrafts}
                permissionRows={permissionRows}
                savingPermissionRole={savingPermissionRole}
                onResetRole={resetRolePermissions}
                onSaveRole={(role) => void saveRolePermissions(role)}
                onTogglePermission={togglePermission}
              />
            </section>

            <ModeratorInvitationsSection
              draft={moderatorInviteDraft}
              invitations={moderatorInvitations}
              isCreating={isCreatingModeratorInvite}
              reviewingInvitationId={reviewingModeratorInviteId}
              onCreate={() => void createModeratorInvite()}
              onDraftChange={(patch) =>
                setModeratorInviteDraft((current) => ({ ...current, ...patch }))
              }
              onReview={(invitation, status) =>
                void reviewModeratorInvite(invitation, status)
              }
            />

            <section className="overflow-hidden rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                <div>
                  <h2 className="text-sm font-bold">Users</h2>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Search and page through accounts before changing access.
                  </p>
                </div>
                {isLoadingAdminData ? (
                  <span className="inline-flex items-center gap-2 text-xs font-semibold text-muted-foreground">
                    <Icon
                      icon="material-symbols:progress-activity"
                      className="size-4 animate-spin text-brand"
                      aria-hidden="true"
                    />
                    Loading
                  </span>
                ) : null}
              </div>

              <div className="grid gap-3 border-b border-border/25 p-3 dark:border-white/8 lg:grid-cols-[minmax(16rem,1fr)_11rem_11rem_8rem]">
                <label className="relative block">
                  <span className="sr-only">Search users</span>
                  <Icon
                    icon="material-symbols:search-rounded"
                    className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
                    aria-hidden="true"
                  />
                  <input
                    value={userSearch}
                    onChange={(event) => {
                      setUserPage((current) => ({ ...current, offset: 0 }));
                      setUserSearch(event.target.value);
                    }}
                    placeholder="Search name, email, or username"
                    className="h-10 w-full rounded-lg bg-background pl-9 pr-3 text-sm outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand"
                  />
                </label>

                <label>
                  <span className="sr-only">Role filter</span>
                  <select
                    value={roleFilter}
                    onChange={(event) => {
                      setUserPage((current) => ({ ...current, offset: 0 }));
                      setRoleFilter(event.target.value as "all" | CroxPlatformRole);
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All roles</option>
                    {(Object.keys(roleLabels) as CroxPlatformRole[]).map((role) => (
                      <option key={role} value={role}>
                        {roleLabels[role]}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  <span className="sr-only">Account status filter</span>
                  <select
                    value={accountStatusFilter}
                    onChange={(event) => {
                      setUserPage((current) => ({ ...current, offset: 0 }));
                      setAccountStatusFilter(
                        event.target.value as "all" | CroxAccountStatus,
                      );
                    }}
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    <option value="all">All statuses</option>
                    {(Object.keys(accountStatusLabels) as CroxAccountStatus[]).map(
                      (accountStatus) => (
                        <option key={accountStatus} value={accountStatus}>
                          {accountStatusLabels[accountStatus]}
                        </option>
                      ),
                    )}
                  </select>
                </label>

                <label>
                  <span className="sr-only">Page size</span>
                  <select
                    value={userPage.limit}
                    onChange={(event) =>
                      setUserPage((current) => ({
                        ...current,
                        limit: Number(event.target.value),
                        offset: 0,
                      }))
                    }
                    className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand"
                  >
                    {[25, 50, 100].map((size) => (
                      <option key={size} value={size}>
                        {size} / page
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="overflow-x-auto">
                <table className="min-w-[1080px] table-fixed text-left text-sm">
                  <thead className="border-b border-border/25 bg-muted/20 text-[11px] font-bold uppercase tracking-[0.12em] text-muted-foreground dark:border-white/8">
                    <tr>
                      <th className="w-[23%] px-4 py-3">User</th>
                      <th className="w-[21%] px-3 py-3">Email</th>
                      <th className="w-[14%] px-3 py-3">Role</th>
                      <th className="w-[12%] px-3 py-3">Account</th>
                      <th className="w-[12%] px-3 py-3">Access</th>
                      <th className="w-[8%] px-3 py-3">Joined</th>
                      <th className="w-[10%] px-3 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border/20 dark:divide-white/8">
                    {isLoadingAdminData ? <TableBodySkeleton columns={7} rows={6} /> : null}

                    {!isLoadingAdminData && users.length === 0 ? (
                      <tr>
                        <td
                          colSpan={7}
                          className="px-4 py-8 text-center text-sm font-medium text-muted-foreground"
                        >
                          No users found.
                        </td>
                      </tr>
                    ) : null}

                    {users.map((adminUser) => {
                      const isSelf = adminUser.id === user?.id;
                      return (
                        <tr key={adminUser.id} className="bg-background/35">
                          <td className="px-4 py-3">
                            <div className="flex min-w-0 items-center gap-2">
                              <div className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-brand/12 text-xs font-black text-brand">
                                {displayInitials(adminUser)}
                              </div>
                              <div className="min-w-0">
                                <div className="flex min-w-0 items-center gap-2">
                                  <span className="truncate font-bold">
                                    {displayUserName(adminUser)}
                                  </span>
                                  {isSelf ? (
                                    <span className="rounded-full bg-muted px-1.5 py-0.5 text-[10px] font-bold uppercase text-muted-foreground">
                                      You
                                    </span>
                                  ) : null}
                                </div>
                                <span className="block truncate text-xs text-muted-foreground">
                                  {adminUser.username ? `@${adminUser.username}` : "No username"}
                                </span>
                              </div>
                            </div>
                          </td>
                          <td className="px-3 py-3">
                            <span className="block truncate text-xs font-medium text-muted-foreground">
                              {adminUser.email ?? "No email"}
                            </span>
                          </td>
                          <td className="px-3 py-3">
                            <select
                              value={adminUser.platform_role}
                              disabled={isSelf || actionUserId === adminUser.id}
                              onChange={(event) =>
                                void changeRole(
                                  adminUser,
                                  event.target.value as CroxPlatformRole,
                                )
                              }
                              className="h-9 w-full cursor-pointer rounded-lg bg-background px-2.5 text-xs font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
                            >
                              {(Object.keys(roleLabels) as CroxPlatformRole[]).map((role) => (
                                <option key={role} value={role}>
                                  {roleLabels[role]}
                                </option>
                              ))}
                            </select>
                          </td>
                          <td className="px-3 py-3">
                            <div className="flex flex-col items-start gap-1">
                              <AccountStatusBadge user={adminUser} />
                              {adminUser.restriction_reason ? (
                                <span className="line-clamp-2 text-[11px] leading-4 text-muted-foreground">
                                  {adminUser.restriction_reason}
                                </span>
                              ) : null}
                            </div>
                          </td>
                          <td className="px-3 py-3">
                            <div className="flex flex-col items-start gap-1">
                              <span
                                className={cn(
                                  "inline-flex rounded-full px-2 py-1 text-[11px] font-bold",
                                  adminUser.onboarding_completed_at
                                    ? "bg-brand/10 text-brand"
                                    : "bg-muted text-muted-foreground",
                                )}
                              >
                                {adminUser.onboarding_completed_at ? "Onboarded" : "Pending"}
                              </span>
                              {hasClipUploadAccess(adminUser) ? (
                                <span
                                  className="inline-flex max-w-[180px] rounded-full bg-sky-500/10 px-2 py-1 text-[11px] font-bold text-sky-700 ring-1 ring-sky-500/20 dark:text-sky-300"
                                  title={clipUploadAccessSummary(adminUser)}
                                >
                                  <span className="truncate">
                                    {clipUploadAccessSummary(adminUser)}
                                  </span>
                                </span>
                              ) : null}
                              {moderatorAssignmentSummary(adminUser) ? (
                                <span
                                  className="inline-flex max-w-[180px] rounded-full bg-violet-500/10 px-2 py-1 text-[11px] font-bold text-violet-700 ring-1 ring-violet-500/20 dark:text-violet-300"
                                  title={moderatorAssignmentSummary(adminUser) ?? undefined}
                                >
                                  <span className="truncate">
                                    {moderatorAssignmentSummary(adminUser)}
                                  </span>
                                </span>
                              ) : null}
                            </div>
                          </td>
                          <td className="px-3 py-3 text-xs font-medium text-muted-foreground">
                            {formatDate(adminUser.created_at)}
                          </td>
                          <td className="px-3 py-3 text-right">
                            <div className="flex flex-wrap justify-end gap-1.5">
                              <Button
                                type="button"
                                size="sm"
                                variant="secondary"
                                disabled={isSelf || actionUserId === adminUser.id}
                                onClick={() =>
                                  openModeratorRoleDialog(
                                    adminUser,
                                    adminUser.platform_role === "super_moderator"
                                      ? "super_moderator"
                                      : "moderator",
                                  )
                                }
                                className={cn(
                                  "h-8 cursor-pointer px-2 text-xs disabled:cursor-not-allowed",
                                  adminUser.platform_role === "moderator" ||
                                    adminUser.platform_role === "super_moderator"
                                    ? ""
                                    : "hidden",
                                )}
                              >
                                Edit scope
                              </Button>
                              <Button
                                type="button"
                                size="sm"
                                variant="secondary"
                                disabled={isSelf || actionUserId === adminUser.id}
                                onClick={() =>
                                  hasClipUploadAccess(adminUser)
                                    ? void updateClipUploadAccess(adminUser, false)
                                    : openClipGrantDialog(adminUser)
                                }
                                className="h-8 cursor-pointer px-2 text-xs disabled:cursor-not-allowed"
                              >
                                {hasClipUploadAccess(adminUser) ? "Revoke clips" : "Allow clips"}
                              </Button>
                              <Button
                                type="button"
                                size="sm"
                                variant="secondary"
                                onClick={() => void openRestrictionHistory(adminUser)}
                                className="h-8 cursor-pointer px-2 text-xs"
                              >
                                History
                              </Button>
                              {adminUser.account_status === "active" ? (
                                <>
                                  <Button
                                    type="button"
                                    size="sm"
                                    variant="secondary"
                                    disabled={isSelf || actionUserId === adminUser.id}
                                    onClick={() =>
                                      openRestrictionDialog(adminUser, "suspended")
                                    }
                                    className="h-8 cursor-pointer px-2 text-xs disabled:cursor-not-allowed"
                                  >
                                    Suspend
                                  </Button>
                                  <Button
                                    type="button"
                                    size="sm"
                                    variant="secondary"
                                    disabled={isSelf || actionUserId === adminUser.id}
                                    onClick={() =>
                                      openRestrictionDialog(adminUser, "banned")
                                    }
                                    className="h-8 cursor-pointer px-2 text-xs text-destructive disabled:cursor-not-allowed"
                                  >
                                    Ban
                                  </Button>
                                </>
                              ) : (
                                <Button
                                  type="button"
                                  size="sm"
                                  variant="secondary"
                                  disabled={isSelf || actionUserId === adminUser.id}
                                  onClick={() =>
                                    openRestrictionDialog(adminUser, "active")
                                  }
                                  className="h-8 cursor-pointer px-2 text-xs disabled:cursor-not-allowed"
                                >
                                  Restore
                                </Button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/25 px-4 py-3 text-xs text-muted-foreground dark:border-white/8">
                <span className="font-medium">
                  Showing {pageStart}-{pageEnd} of {userPage.total}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoPrevious || isLoadingAdminData}
                    onClick={() =>
                      void loadAdminData(Math.max(0, userPage.offset - userPage.limit))
                    }
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    <Icon icon="material-symbols:chevron-left-rounded" className="size-4" aria-hidden="true" />
                    Previous
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={!canGoNext || isLoadingAdminData}
                    onClick={() => void loadAdminData(userPage.offset + userPage.limit)}
                    className="cursor-pointer disabled:cursor-not-allowed"
                  >
                    Next
                    <Icon icon="material-symbols:chevron-right-rounded" className="size-4" aria-hidden="true" />
                  </Button>
                </div>
              </div>
            </section>

            {isPermissionMatrixExpanded ? (
              <div
                className="fixed inset-0 z-50 bg-background/92 p-3 backdrop-blur-xl sm:p-6"
                role="dialog"
                aria-modal="true"
                aria-label="Expanded role access table"
              >
                <div className="flex h-full flex-col overflow-hidden rounded-xl bg-background ring-1 ring-border/25 dark:ring-white/10">
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/25 px-4 py-3 dark:border-white/8">
                    <div>
                      <h2 className="text-base font-bold">Role access</h2>
                      <p className="mt-1 text-xs text-muted-foreground">
                        Full-width permission matrix.
                      </p>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      onClick={() => setIsPermissionMatrixExpanded(false)}
                      className="cursor-pointer"
                    >
                      <Icon
                        icon="material-symbols:close-fullscreen-rounded"
                        className="size-4"
                        aria-hidden="true"
                      />
                      Collapse
                    </Button>
                  </div>
                  <div className="min-h-0 flex-1 overflow-auto">
                    <RolePermissionMatrix
                      changedRoles={changedRoles}
                      isExpanded
                      permissionDrafts={permissionDrafts}
                      permissionRows={permissionRows}
                      savingPermissionRole={savingPermissionRole}
                      onResetRole={resetRolePermissions}
                      onSaveRole={(role) => void saveRolePermissions(role)}
                      onTogglePermission={togglePermission}
                    />
                  </div>
                </div>
              </div>
            ) : null}

            {restrictionDraft ? (
              <UserRestrictionDialog
                draft={restrictionDraft}
                isSaving={isSavingRestriction}
                onChange={setRestrictionDraft}
                onClose={() => {
                  if (!isSavingRestriction) setRestrictionDraft(null);
                }}
                onSubmit={() => void saveUserRestriction()}
              />
            ) : null}

            {clipGrantDraft ? (
              <ClipGrantDialog
                draft={clipGrantDraft}
                issueRooms={issueRooms}
                isSaving={isSavingClipGrant}
                onChange={setClipGrantDraft}
                onClose={() => {
                  if (!isSavingClipGrant) setClipGrantDraft(null);
                }}
                onSubmit={() => void saveClipGrant()}
              />
            ) : null}

            {moderatorRoleDraft ? (
              <ModeratorRoleDialog
                draft={moderatorRoleDraft}
                isSaving={isSavingModeratorRole}
                onChange={setModeratorRoleDraft}
                onClose={() => {
                  if (!isSavingModeratorRole) setModeratorRoleDraft(null);
                }}
                onSubmit={() => void saveModeratorRoleAssignment()}
              />
            ) : null}

            {restrictionHistory ? (
              <RestrictionHistoryDialog
                history={restrictionHistory}
                onClose={() => setRestrictionHistory(null)}
              />
            ) : null}
          </>
        ) : null}
      </section>
    </>
  );
}

function RoleCountCard({ role, value }: { role: CroxPlatformRole; value: number }) {
  return (
    <div className="rounded-xl bg-muted/18 p-3 ring-1 ring-border/20 dark:ring-white/8">
      <div className="flex items-center justify-between gap-3">
        <RoleBadge role={role} />
        <p className="text-xl font-black">{value}</p>
      </div>
      <p className="mt-2 text-xs leading-5 text-muted-foreground">
        {roleDescriptions[role]}
      </p>
    </div>
  );
}

function ModeratorRoleDialog({
  draft,
  isSaving,
  onChange,
  onClose,
  onSubmit,
}: {
  draft: ModeratorRoleAssignmentDraft;
  isSaving: boolean;
  onChange: (draft: ModeratorRoleAssignmentDraft) => void;
  onClose: () => void;
  onSubmit: () => void;
}) {
  const isInvalid =
    !draft.state.trim() ||
    draft.reason.trim().length < 5 ||
    draft.allowedActions.length === 0;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/78 p-4 backdrop-blur-xl"
      role="dialog"
      aria-modal="true"
      aria-label="Assign moderator access"
    >
      <div className="w-full max-w-2xl overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
        <div className="flex items-start justify-between gap-4 border-b border-border/25 px-5 py-4 dark:border-white/8">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Direct role assignment
            </p>
            <h2 className="mt-1 text-lg font-bold">
              Assign {roleLabels[draft.platformRole]} access
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {displayUserName(draft.user)} · {draft.user.email ?? "No email"}
            </p>
          </div>
          <button
            type="button"
            disabled={isSaving}
            onClick={onClose}
            className="inline-flex size-9 cursor-pointer items-center justify-center rounded-lg text-muted-foreground ring-1 ring-border/25 transition hover:text-foreground disabled:cursor-not-allowed disabled:opacity-50"
            aria-label="Close moderator access dialog"
          >
            <Icon icon="material-symbols:close-rounded" className="size-5" />
          </button>
        </div>

        <div className="space-y-4 px-5 py-4">
          <div className="rounded-lg bg-brand/8 p-3 text-sm leading-6 text-muted-foreground ring-1 ring-brand/15">
            This updates the user role immediately and creates an active moderator
            scope. The user will receive an in-app notification.
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Role
              </span>
              <select
                value={draft.platformRole}
                disabled={isSaving}
                onChange={(event) =>
                  onChange({
                    ...draft,
                    platformRole: event.target.value as Extract<
                      CroxPlatformRole,
                      "moderator" | "super_moderator"
                    >,
                  })
                }
                className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
              >
                <option value="moderator">Moderator</option>
                <option value="super_moderator">Super moderator</option>
              </select>
            </label>

            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                State
              </span>
              <select
                value={draft.state}
                disabled={isSaving}
                onChange={(event) => onChange({ ...draft, state: event.target.value })}
                className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
              >
                {draft.state &&
                !indianStateOptions.includes(
                  draft.state as (typeof indianStateOptions)[number],
                ) ? (
                  <option value={draft.state}>{draft.state}</option>
                ) : null}
                {indianStateOptions.map((state) => (
                  <option key={state} value={state}>
                    {state}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              District
            </span>
            <input
              value={draft.district}
              disabled={isSaving}
              onChange={(event) => onChange({ ...draft, district: event.target.value })}
              placeholder="Optional, leave empty for all districts"
              className="h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
            />
          </label>

          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Allowed actions
              </span>
              <span className="text-xs font-semibold text-muted-foreground">
                Required
              </span>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {(Object.keys(moderatorActionLabels) as ModeratorAction[]).map(
                (action) => {
                  const isSelected = draft.allowedActions.includes(action);
                  return (
                    <button
                      key={action}
                      type="button"
                      disabled={isSaving}
                      onClick={() =>
                        onChange({
                          ...draft,
                          allowedActions: toggleModeratorListValue(
                            draft.allowedActions,
                            action,
                          ),
                        })
                      }
                      className={cn(
                        "flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-xs font-bold ring-1 transition disabled:cursor-not-allowed disabled:opacity-60",
                        isSelected
                          ? "bg-brand/12 text-brand ring-brand/30"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      <span>{moderatorActionLabels[action]}</span>
                      <Icon
                        icon={
                          isSelected
                            ? "material-symbols:check-circle-rounded"
                            : "material-symbols:add-circle-outline-rounded"
                        }
                        className="size-4"
                        aria-hidden="true"
                      />
                    </button>
                  );
                },
              )}
            </div>
          </div>

          <div className="space-y-2">
            <div>
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Topic scope
              </span>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">
                Leave all unselected for all topics in this area.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {issueTopicOptions
                .filter((topic) => topic.value !== "other")
                .map((topic) => {
                  const isSelected = draft.topics.includes(topic.value);
                  return (
                    <button
                      key={topic.value}
                      type="button"
                      disabled={isSaving}
                      onClick={() =>
                        onChange({
                          ...draft,
                          topics: toggleModeratorListValue(
                            draft.topics,
                            topic.value,
                          ),
                        })
                      }
                      className={cn(
                        "rounded-lg px-2.5 py-1.5 text-[11px] font-bold ring-1 transition disabled:cursor-not-allowed disabled:opacity-60",
                        isSelected
                          ? "bg-brand text-primary-foreground ring-brand"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      {topic.label}
                    </button>
                  );
                })}
            </div>
          </div>

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Expires
            </span>
            <input
              type="datetime-local"
              value={draft.expiresAt}
              disabled={isSaving}
              onChange={(event) =>
                onChange({ ...draft, expiresAt: event.target.value })
              }
              className="h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
            />
            <span className="block text-xs text-muted-foreground">
              Leave empty for no expiry.
            </span>
          </label>

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Reason
            </span>
            <textarea
              value={draft.reason}
              disabled={isSaving}
              onChange={(event) => onChange({ ...draft, reason: event.target.value })}
              rows={3}
              placeholder="Why this user should receive moderator access."
              className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
            />
          </label>
        </div>

        <div className="flex flex-wrap justify-end gap-2 border-t border-border/25 px-5 py-4 dark:border-white/8">
          <Button
            type="button"
            variant="secondary"
            disabled={isSaving}
            onClick={onClose}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            Cancel
          </Button>
          <Button
            type="button"
            disabled={isSaving || isInvalid}
            onClick={onSubmit}
            className="cursor-pointer bg-brand text-primary-foreground hover:bg-brand/90 disabled:cursor-not-allowed"
          >
            {isSaving ? "Assigning..." : "Assign access"}
          </Button>
        </div>
      </div>
    </div>
  );
}

function ClipGrantDialog({
  draft,
  issueRooms,
  isSaving,
  onChange,
  onClose,
  onSubmit,
}: {
  draft: ClipGrantDraft;
  issueRooms: Issue[];
  isSaving: boolean;
  onChange: (draft: ClipGrantDraft) => void;
  onClose: () => void;
  onSubmit: () => void;
}) {
  const needsState = draft.scopeType === "state" || draft.scopeType === "district";
  const needsDistrict = draft.scopeType === "district";
  const needsIssue = draft.scopeType === "issue";
  const isInvalid =
    draft.reason.trim().length < 5 ||
    (needsState && !draft.state.trim()) ||
    (needsDistrict && !draft.district.trim()) ||
    (needsIssue && !draft.issueId.trim());

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/78 p-4 backdrop-blur-xl"
      role="dialog"
      aria-modal="true"
      aria-label="Grant clip upload access"
    >
      <div className="w-full max-w-xl overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
        <div className="flex items-start justify-between gap-4 border-b border-border/25 px-5 py-4 dark:border-white/8">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Clip access
            </p>
            <h2 className="mt-1 text-lg font-bold">Grant upload access</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {displayUserName(draft.user)} · {draft.user.email ?? "No email"}
            </p>
          </div>
          <button
            type="button"
            disabled={isSaving}
            onClick={onClose}
            className="inline-flex size-9 cursor-pointer items-center justify-center rounded-lg text-muted-foreground ring-1 ring-border/25 transition hover:text-foreground disabled:cursor-not-allowed disabled:opacity-50"
            aria-label="Close clip access dialog"
          >
            <Icon icon="material-symbols:close-rounded" className="size-5" />
          </button>
        </div>

        <div className="space-y-4 px-5 py-4">
          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Scope
            </span>
            <select
              value={draft.scopeType}
              disabled={isSaving}
              onChange={(event) =>
                onChange({
                  ...draft,
                  scopeType: event.target.value as ClipGrantScopeType,
                })
              }
              className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
            >
              <option value="global">All issue rooms</option>
              <option value="state">One state</option>
              <option value="district">One district</option>
              <option value="issue">One issue room</option>
            </select>
          </label>

          {needsState ? (
            <div className="grid gap-2 sm:grid-cols-2">
              <label className="block space-y-2">
                <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  State
                </span>
                <input
                  value={draft.state}
                  disabled={isSaving}
                  onChange={(event) =>
                    onChange({ ...draft, state: event.target.value })
                  }
                  placeholder="Assam"
                  className="h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
                />
              </label>
              {needsDistrict ? (
                <label className="block space-y-2">
                  <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                    District
                  </span>
                  <input
                    value={draft.district}
                    disabled={isSaving}
                    onChange={(event) =>
                      onChange({ ...draft, district: event.target.value })
                    }
                    placeholder="Barpeta"
                    className="h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
                  />
                </label>
              ) : null}
            </div>
          ) : null}

          {needsIssue ? (
            <label className="block space-y-2">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Issue room
              </span>
              <select
                value={draft.issueId}
                disabled={isSaving}
                onChange={(event) =>
                  onChange({ ...draft, issueId: event.target.value })
                }
                className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-semibold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-60"
              >
                <option value="">Select an approved issue room</option>
                {issueRooms.map((issue) => (
                  <option key={issue.id} value={issue.id}>
                    {issue.title}
                  </option>
                ))}
              </select>
            </label>
          ) : null}

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Expires
            </span>
            <input
              type="datetime-local"
              value={draft.expiresAt}
              disabled={isSaving}
              onChange={(event) =>
                onChange({ ...draft, expiresAt: event.target.value })
              }
              className="h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
            />
            <span className="block text-xs text-muted-foreground">
              Leave empty for no expiry.
            </span>
          </label>

          <label className="block space-y-2">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Reason
            </span>
            <textarea
              value={draft.reason}
              disabled={isSaving}
              onChange={(event) =>
                onChange({ ...draft, reason: event.target.value })
              }
              rows={3}
              placeholder="Why this user should be allowed to upload clips."
              className="w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand disabled:opacity-60"
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-border/25 px-5 py-4 dark:border-white/8">
          <Button
            type="button"
            variant="secondary"
            disabled={isSaving}
            onClick={onClose}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            Cancel
          </Button>
          <Button
            type="button"
            disabled={isSaving || isInvalid}
            onClick={onSubmit}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            {isSaving ? (
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            ) : null}
            Grant access
          </Button>
        </div>
      </div>
    </div>
  );
}

function ModeratorInvitationsSection({
  draft,
  invitations,
  isCreating,
  reviewingInvitationId,
  onCreate,
  onDraftChange,
  onReview,
}: {
  draft: ModeratorInviteDraft;
  invitations: ModeratorInvitation[];
  isCreating: boolean;
  reviewingInvitationId: string | null;
  onCreate: () => void;
  onDraftChange: (patch: Partial<ModeratorInviteDraft>) => void;
  onReview: (
    invitation: ModeratorInvitation,
    status: "approved" | "rejected" | "cancelled",
  ) => void;
}) {
  return (
    <section className="rounded-xl bg-muted/18 ring-1 ring-border/20 dark:ring-white/8">
      <div className="border-b border-border/25 px-4 py-3 dark:border-white/8">
        <h2 className="text-sm font-bold">Moderator invites</h2>
        <p className="mt-1 text-xs text-muted-foreground">
          Send an in-app invite to an existing Croxz user, collect their acceptance form, then approve a scoped moderator assignment.
        </p>
      </div>

      <div className="grid gap-3 p-4 lg:grid-cols-[18rem_minmax(0,1fr)]">
        <div className="space-y-3 rounded-lg bg-background/45 p-3 ring-1 ring-border/20 dark:ring-white/8">
          <label className="block space-y-1.5">
            <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
              User email
            </span>
            <input
              value={draft.email}
              onChange={(event) => onDraftChange({ email: event.target.value })}
              placeholder="person@example.com"
              className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-1">
            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                State
              </span>
              <select
                value={draft.state}
                onChange={(event) => onDraftChange({ state: event.target.value })}
                className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              >
                {draft.state &&
                !indianStateOptions.includes(
                  draft.state as (typeof indianStateOptions)[number],
                ) ? (
                  <option value={draft.state}>{draft.state}</option>
                ) : null}
                {indianStateOptions.map((state) => (
                  <option key={state} value={state}>
                    {state}
                  </option>
                ))}
              </select>
            </label>
            <label className="block space-y-1.5">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                District
              </span>
              <input
                value={draft.district}
                onChange={(event) => onDraftChange({ district: event.target.value })}
                placeholder="Optional"
                className="h-10 w-full rounded-lg bg-background px-3 text-xs font-semibold outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
              />
            </label>
          </div>
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Allowed actions
              </span>
              <span className="text-[10px] font-semibold text-muted-foreground">
                Required
              </span>
            </div>
            <div className="grid gap-2">
              {(Object.keys(moderatorActionLabels) as ModeratorAction[]).map(
                (action) => {
                  const isSelected = draft.allowedActions.includes(action);
                  return (
                    <button
                      key={action}
                      type="button"
                      onClick={() =>
                        onDraftChange({
                          allowedActions: toggleModeratorListValue(
                            draft.allowedActions,
                            action,
                          ),
                        })
                      }
                      className={cn(
                        "flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-xs font-bold ring-1 transition",
                        isSelected
                          ? "bg-brand/12 text-brand ring-brand/30"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      <span>{moderatorActionLabels[action]}</span>
                      <Icon
                        icon={
                          isSelected
                            ? "material-symbols:check-circle-rounded"
                            : "material-symbols:add-circle-outline-rounded"
                        }
                        className="size-4"
                        aria-hidden="true"
                      />
                    </button>
                  );
                },
              )}
            </div>
          </div>
          <div className="space-y-2">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Topic scope
              </span>
              <p className="mt-1 text-[11px] leading-4 text-muted-foreground">
                Leave all unselected for all topics in this area.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {issueTopicOptions
                .filter((topic) => topic.value !== "other")
                .map((topic) => {
                  const isSelected = draft.topics.includes(topic.value);
                  return (
                    <button
                      key={topic.value}
                      type="button"
                      onClick={() =>
                        onDraftChange({
                          topics: toggleModeratorListValue(
                            draft.topics,
                            topic.value,
                          ),
                        })
                      }
                      className={cn(
                        "rounded-lg px-2.5 py-1.5 text-[11px] font-bold ring-1 transition",
                        isSelected
                          ? "bg-brand text-primary-foreground ring-brand"
                          : "bg-background text-muted-foreground ring-border/25 hover:text-foreground",
                      )}
                    >
                      {topic.label}
                    </button>
                  );
                })}
            </div>
          </div>
          <label className="block space-y-1.5">
            <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Reason
            </span>
            <textarea
              value={draft.invitationReason}
              onChange={(event) =>
                onDraftChange({ invitationReason: event.target.value })
              }
              rows={3}
              placeholder="Why this person should moderate this area."
              className="w-full resize-none rounded-lg bg-background px-3 py-2 text-xs font-semibold leading-5 outline-none ring-1 ring-border/30 focus-visible:ring-2 focus-visible:ring-brand"
            />
          </label>
          <Button
            type="button"
            size="sm"
            disabled={isCreating}
            onClick={onCreate}
            className="w-full bg-brand text-primary-foreground hover:bg-brand/90"
          >
            <Icon icon="material-symbols:send-rounded" className="size-4" aria-hidden="true" />
            {isCreating ? "Sending..." : "Send in-app invite"}
          </Button>
        </div>

        <div className="space-y-2">
          {invitations.length === 0 ? (
            <div className="rounded-lg bg-background/45 p-4 text-sm text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              No moderator invitations yet.
            </div>
          ) : null}
          {invitations.map((invitation) => {
            const canApprove = invitation.status === "accepted_pending_review";
            const canCancel = invitation.status === "pending";
            return (
              <article
                key={invitation.id}
                className="rounded-lg bg-background/45 p-3 ring-1 ring-border/20 dark:ring-white/8"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold">{invitation.email}</span>
                      <span className="rounded-full bg-muted/30 px-2 py-0.5 text-[10px] font-black uppercase tracking-[0.12em] text-muted-foreground">
                        {invitation.status.replaceAll("_", " ")}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {invitation.state}
                      {invitation.district ? ` / ${invitation.district}` : ""} ·{" "}
                      {invitation.allowed_actions
                        .map((action) => moderatorActionLabels[action])
                        .join(", ")}
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Topics:{" "}
                      {invitation.topics.length > 0
                        ? invitation.topics.join(", ")
                        : "all topics"}
                    </p>
                    {invitation.acceptance_reason ? (
                      <p className="mt-2 line-clamp-2 text-xs leading-5 text-muted-foreground">
                        {invitation.acceptance_reason}
                      </p>
                    ) : null}
                  </div>
                  <div className="flex flex-wrap justify-end gap-2">
                    {canApprove ? (
                      <>
                        <Button
                          type="button"
                          size="sm"
                          disabled={reviewingInvitationId === invitation.id}
                          onClick={() => onReview(invitation, "approved")}
                          className="bg-brand text-primary-foreground hover:bg-brand/90"
                        >
                          Approve
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="secondary"
                          disabled={reviewingInvitationId === invitation.id}
                          onClick={() => onReview(invitation, "rejected")}
                        >
                          Reject
                        </Button>
                      </>
                    ) : null}
                    {canCancel ? (
                      <Button
                        type="button"
                        size="sm"
                        variant="secondary"
                        disabled={reviewingInvitationId === invitation.id}
                        onClick={() => onReview(invitation, "cancelled")}
                      >
                        Cancel
                      </Button>
                    ) : null}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

function toggleModeratorListValue<T extends string>(values: T[], value: T): T[] {
  return values.includes(value)
    ? values.filter((item) => item !== value)
    : [...values, value];
}

function hasClipUploadAccess(user: Pick<AdminUser, "active_capabilities">) {
  return user.active_capabilities.includes("issue_video:create");
}

function clipUploadAccessSummary(user: AdminUser) {
  const grants = user.active_capability_grants.filter(
    (grant) => grant.capability === "issue_video:create",
  );
  if (grants.length === 0) return "Clip upload";

  const grant = grants[0];
  const scope =
    grant.scope_type === "global"
      ? "all rooms"
      : grant.scope_type === "state"
        ? grant.state || "state"
        : grant.scope_type === "district"
          ? [grant.state, grant.district].filter(Boolean).join(" / ") || "district"
          : "issue room";
  const expiry = grant.expires_at ? ` until ${formatDate(grant.expires_at)}` : "";
  return `Clips: ${scope}${expiry}`;
}

function moderatorAssignmentSummary(user: AdminUser) {
  const assignments = user.moderator_assignments ?? [];
  if (assignments.length === 0) return null;

  const assignment = assignments[0];
  const place = [assignment.state, assignment.district].filter(Boolean).join(" / ");
  const topic = assignment.topics.length > 0 ? assignment.topics.join(", ") : "all topics";
  const extra = assignments.length > 1 ? ` +${assignments.length - 1}` : "";
  return `Issue scope: ${place || "all areas"} · ${topic}${extra}`;
}

function RolePermissionMatrix({
  changedRoles,
  isExpanded = false,
  permissionDrafts,
  permissionRows,
  savingPermissionRole,
  onResetRole,
  onSaveRole,
  onTogglePermission,
}: {
  changedRoles: Set<CroxPlatformRole>;
  isExpanded?: boolean;
  permissionDrafts: Record<CroxPlatformRole, string[]>;
  permissionRows: string[];
  savingPermissionRole: CroxPlatformRole | null;
  onResetRole: (role: CroxPlatformRole) => void;
  onSaveRole: (role: CroxPlatformRole) => void;
  onTogglePermission: (role: CroxPlatformRole, permission: string) => void;
}) {
  const roles = Object.keys(roleLabels) as CroxPlatformRole[];

  return (
    <div className={cn("overflow-x-auto", isExpanded ? "h-full" : "")}>
      <table className="min-w-[760px] table-fixed text-left text-sm">
        <thead className="border-b border-border/25 bg-muted/20 text-xs dark:border-white/8">
          <tr>
            <th className="w-[34%] px-4 py-3 font-bold">Permission</th>
            {roles.map((role) => (
              <th key={role} className="px-3 py-3 align-top font-bold">
                <div className="flex flex-col gap-1">
                  <RoleBadge role={role} />
                  <span className="text-[11px] font-medium leading-4 text-muted-foreground">
                    {roleDescriptions[role]}
                  </span>
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border/20 dark:divide-white/8">
          {permissionRows.map((permission) => (
            <tr key={permission} className="bg-background/45">
              <td className="px-4 py-3">
                <div className="font-semibold">{permissionLabel(permission)}</div>
                <div className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                  {permission}
                </div>
              </td>
              {roles.map((role) => {
                const checked = permissionDrafts[role].includes(permission);
                const locked = isLockedPermission(role, permission);
                const disabled = Boolean(savingPermissionRole) || locked;
                return (
                  <td key={`${role}:${permission}`} className="px-3 py-3">
                    <button
                      type="button"
                      disabled={disabled}
                      onClick={() => onTogglePermission(role, permission)}
                      className={cn(
                        "inline-flex h-9 w-12 items-center justify-center rounded-lg ring-1 transition",
                        checked
                          ? "bg-brand/15 text-brand ring-brand/25"
                          : "bg-muted/20 text-muted-foreground ring-border/25",
                        disabled
                          ? "cursor-not-allowed opacity-60"
                          : "cursor-pointer hover:ring-brand/45",
                      )}
                      aria-pressed={checked}
                      aria-label={`${checked ? "Remove" : "Add"} ${permissionLabel(permission)} for ${roleLabels[role]}`}
                      title={locked ? "Locked for admin recovery" : undefined}
                    >
                      <Icon
                        icon={
                          checked
                            ? "material-symbols:check-rounded"
                            : "material-symbols:remove-rounded"
                        }
                        className="size-5"
                        aria-hidden="true"
                      />
                    </button>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
        <tfoot className="border-t border-border/25 bg-muted/20 dark:border-white/8">
          <tr>
            <td className="px-4 py-3 text-xs font-medium text-muted-foreground">
              Save changes per role.
            </td>
            {roles.map((role) => {
              const hasChanges = changedRoles.has(role);
              const isSaving = savingPermissionRole === role;
              return (
                <td key={role} className="px-3 py-3">
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      size="sm"
                      disabled={!hasChanges || Boolean(savingPermissionRole)}
                      onClick={() => onSaveRole(role)}
                      className="h-8 cursor-pointer px-2.5 text-xs disabled:cursor-not-allowed"
                    >
                      {isSaving ? (
                        <Icon
                          icon="material-symbols:progress-activity"
                          className="size-4 animate-spin"
                          aria-hidden="true"
                        />
                      ) : (
                        <Icon icon="material-symbols:save-rounded" className="size-4" aria-hidden="true" />
                      )}
                      Save
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      disabled={!hasChanges || Boolean(savingPermissionRole)}
                      onClick={() => onResetRole(role)}
                      className="h-8 cursor-pointer px-2.5 text-xs disabled:cursor-not-allowed"
                    >
                      Reset
                    </Button>
                  </div>
                </td>
              );
            })}
          </tr>
        </tfoot>
      </table>
    </div>
  );
}

function RoleBadge({ role }: { role: CroxPlatformRole }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-black ring-1",
        roleTone[role],
      )}
    >
      {roleLabels[role]}
    </span>
  );
}

function AccountStatusBadge({ user }: { user: AdminUser }) {
  const label =
    user.account_status === "suspended" && user.suspended_until
      ? `Suspended until ${formatDateTime(user.suspended_until)}`
      : accountStatusLabels[user.account_status];

  return (
    <span
      className={cn(
        "inline-flex rounded-full px-2 py-1 text-[11px] font-bold ring-1",
        accountStatusTone[user.account_status],
      )}
    >
      {label}
    </span>
  );
}

function UserRestrictionDialog({
  draft,
  isSaving,
  onChange,
  onClose,
  onSubmit,
}: {
  draft: RestrictionDraft;
  isSaving: boolean;
  onChange: (draft: RestrictionDraft) => void;
  onClose: () => void;
  onSubmit: () => void;
}) {
  const isSuspension = draft.accountStatus === "suspended";
  const isRestore = draft.accountStatus === "active";
  const title = isRestore
    ? "Restore account"
    : draft.accountStatus === "banned"
      ? "Ban account"
      : "Suspend account";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/78 p-4 backdrop-blur-xl"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="w-full max-w-xl overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
        <div className="flex items-start justify-between gap-4 border-b border-border/25 px-5 py-4 dark:border-white/8">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Account restriction
            </p>
            <h2 className="mt-1 text-lg font-bold">{title}</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {displayUserName(draft.user)} · {draft.user.email ?? "No email"}
            </p>
          </div>
          <button
            type="button"
            disabled={isSaving}
            onClick={onClose}
            className="inline-flex size-9 cursor-pointer items-center justify-center rounded-lg text-muted-foreground ring-1 ring-border/25 transition hover:text-foreground disabled:cursor-not-allowed disabled:opacity-50"
            aria-label="Close restriction dialog"
          >
            <Icon icon="material-symbols:close-rounded" className="size-5" />
          </button>
        </div>

        <div className="space-y-4 px-5 py-4">
          <div className="grid gap-2">
            <label className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              Action
            </label>
            <select
              value={draft.accountStatus}
              disabled={isSaving}
              onChange={(event) => {
                const accountStatus = event.target.value as CroxAccountStatus;
                onChange({
                  ...draft,
                  accountStatus,
                  duration: accountStatus === "suspended" ? "7d" : "24h",
                  suspendedUntil:
                    accountStatus === "suspended"
                      ? toDatetimeLocalValue(addDays(7))
                      : "",
                });
              }}
              className="h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
            >
              <option value="suspended">Suspend temporarily</option>
              <option value="banned">Ban from posting</option>
              <option value="active">Restore account</option>
            </select>
          </div>

          {isSuspension ? (
            <div className="grid gap-2 sm:grid-cols-[10rem_1fr]">
              <label>
                <span className="block text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Duration
                </span>
                <select
                  value={draft.duration}
                  disabled={isSaving}
                  onChange={(event) => {
                    const duration = event.target.value as RestrictionDraft["duration"];
                    onChange({
                      ...draft,
                      duration,
                      suspendedUntil:
                        duration === "custom"
                          ? draft.suspendedUntil
                          : toDatetimeLocalValue(durationToDate(duration)),
                    });
                  }}
                  className="mt-2 h-10 w-full cursor-pointer rounded-lg bg-background px-3 text-sm font-bold outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <option value="24h">24 hours</option>
                  <option value="7d">7 days</option>
                  <option value="30d">30 days</option>
                  <option value="custom">Custom</option>
                </select>
              </label>
              <label>
                <span className="block text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                  Ends at
                </span>
                <input
                  type="datetime-local"
                  value={draft.suspendedUntil}
                  disabled={isSaving || draft.duration !== "custom"}
                  onChange={(event) =>
                    onChange({ ...draft, suspendedUntil: event.target.value })
                  }
                  className="mt-2 h-10 w-full rounded-lg bg-background px-3 text-sm outline-none ring-1 ring-border/30 transition focus:ring-brand disabled:opacity-60"
                />
              </label>
            </div>
          ) : null}

          <label className="block">
            <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
              {isRestore ? "Restore reason" : "User-visible reason"}
            </span>
            <textarea
              value={draft.reason}
              disabled={isSaving}
              onChange={(event) =>
                onChange({ ...draft, reason: event.target.value })
              }
              rows={4}
              placeholder={
                isRestore
                  ? "Example: Appeal reviewed and account restored."
                  : "Example: Repeated abusive comments after warning."
              }
              className="mt-2 w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand disabled:opacity-60"
            />
          </label>

          {!isRestore ? (
            <label className="block">
              <span className="text-xs font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Internal note
              </span>
              <textarea
                value={draft.internalNote}
                disabled={isSaving}
                onChange={(event) =>
                  onChange({ ...draft, internalNote: event.target.value })
                }
                rows={3}
                placeholder="Optional moderator-only context."
                className="mt-2 w-full resize-none rounded-lg bg-background px-3 py-2 text-sm leading-6 outline-none ring-1 ring-border/30 transition placeholder:text-muted-foreground/70 focus:ring-brand disabled:opacity-60"
              />
            </label>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-border/25 px-5 py-4 dark:border-white/8">
          <Button
            type="button"
            variant="secondary"
            disabled={isSaving}
            onClick={onClose}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            Cancel
          </Button>
          <Button
            type="button"
            disabled={isSaving || draft.reason.trim().length < 5}
            onClick={onSubmit}
            className="cursor-pointer disabled:cursor-not-allowed"
          >
            {isSaving ? (
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin"
                aria-hidden="true"
              />
            ) : null}
            {isRestore ? "Restore" : "Apply"}
          </Button>
        </div>
      </div>
    </div>
  );
}

function RestrictionHistoryDialog({
  history,
  onClose,
}: {
  history: RestrictionHistoryState;
  onClose: () => void;
}) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/78 p-4 backdrop-blur-xl"
      role="dialog"
      aria-modal="true"
      aria-label="Restriction history"
    >
      <div className="flex max-h-[82vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl bg-background ring-1 ring-border/30 dark:ring-white/10">
        <div className="flex items-start justify-between gap-4 border-b border-border/25 px-5 py-4 dark:border-white/8">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-brand">
              Restriction history
            </p>
            <h2 className="mt-1 text-lg font-bold">
              {displayUserName(history.user)}
            </h2>
            <p className="mt-1 text-sm text-muted-foreground">
              {history.user.email ?? "No email"}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex size-9 cursor-pointer items-center justify-center rounded-lg text-muted-foreground ring-1 ring-border/25 transition hover:text-foreground"
            aria-label="Close restriction history"
          >
            <Icon icon="material-symbols:close-rounded" className="size-5" />
          </button>
        </div>

        <div className="min-h-0 overflow-y-auto p-4">
          {history.isLoading ? (
            <div className="flex items-center gap-2 rounded-xl bg-muted/18 px-3 py-4 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              <Icon
                icon="material-symbols:progress-activity"
                className="size-4 animate-spin text-brand"
                aria-hidden="true"
              />
              Loading history
            </div>
          ) : null}

          {history.error ? (
            <p className="rounded-xl bg-destructive/10 px-3 py-3 text-sm font-semibold text-destructive ring-1 ring-destructive/20">
              {history.error}
            </p>
          ) : null}

          {!history.isLoading && !history.error && history.items.length === 0 ? (
            <p className="rounded-xl bg-muted/18 px-3 py-6 text-center text-sm font-medium text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
              No restriction history for this user yet.
            </p>
          ) : null}

          <div className="space-y-3">
            {history.items.map((item) => (
              <article
                key={item.id}
                className="rounded-xl bg-muted/14 p-3 ring-1 ring-border/20 dark:ring-white/8"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <span className="inline-flex rounded-full bg-muted px-2 py-1 text-[11px] font-black uppercase tracking-[0.08em] text-muted-foreground">
                      {restrictionEventLabel(item.event_type)}
                    </span>
                    <p className="mt-2 text-sm font-bold">
                      {item.actor_display_name ?? item.actor_email ?? "Admin user"}
                    </p>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {item.actor_email ?? item.actor_user_id}
                    </p>
                  </div>
                  <time className="text-xs font-semibold text-muted-foreground">
                    {formatDateTime(item.created_at)}
                  </time>
                </div>

                <div className="mt-3 grid gap-2 text-xs sm:grid-cols-2">
                  <RestrictionHistoryField
                    label="Status"
                    value={`${item.old_account_status ?? "unknown"} -> ${
                      item.new_account_status ?? "unknown"
                    }`}
                  />
                  <RestrictionHistoryField
                    label="Suspended until"
                    value={
                      item.suspended_until
                        ? formatDateTime(item.suspended_until)
                        : "Not set"
                    }
                  />
                  <RestrictionHistoryField
                    label="Reason"
                    value={item.reason ?? "No reason recorded."}
                  />
                  <RestrictionHistoryField
                    label="Internal note"
                    value={item.internal_note ?? "No internal note."}
                  />
                </div>
              </article>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function RestrictionHistoryField({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="rounded-lg bg-background/55 px-3 py-2 ring-1 ring-border/20 dark:ring-white/8">
      <p className="text-[10px] font-black uppercase tracking-[0.12em] text-muted-foreground">
        {label}
      </p>
      <p className="mt-1 break-words font-semibold leading-5">{value}</p>
    </div>
  );
}

function StatusPanel({ icon, title }: { icon: string; title: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl bg-muted/20 p-4 text-sm font-semibold text-muted-foreground ring-1 ring-border/20 dark:ring-white/8">
      <Icon icon={icon} className="size-5 text-brand" aria-hidden="true" />
      {title}
    </div>
  );
}

function displayUserName(user: AdminUser) {
  return user.display_name ?? user.username ?? user.email ?? "Croxz user";
}

function displayInitials(user: AdminUser) {
  const source = displayUserName(user);
  return source
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

function addDays(days: number) {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return date;
}

function durationToDate(duration: RestrictionDraft["duration"]) {
  if (duration === "24h") {
    const date = new Date();
    date.setHours(date.getHours() + 24);
    return date;
  }
  if (duration === "30d") return addDays(30);
  return addDays(7);
}

function toDatetimeLocalValue(date: Date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

function restrictionEventLabel(eventType: string) {
  if (eventType === "user.suspended") return "Suspended";
  if (eventType === "user.banned") return "Banned";
  if (eventType === "user.restored") return "Restored";
  return eventType;
}

function roleCatalogToDrafts(roleCatalog: RoleCatalogItem[]) {
  return (Object.keys(roleLabels) as CroxPlatformRole[]).reduce(
    (drafts, role) => {
      drafts[role] = [
        ...(roleCatalog
          .find((item) => item.role === role)
          ?.permissions.filter(isEditablePermission) ?? []),
      ];
      return drafts;
    },
    {
      normal_user: [],
      moderator: [],
      super_moderator: [],
      admin: [],
      super_admin: [],
    } as Record<CroxPlatformRole, string[]>,
  );
}

function samePermissionSet(left: string[], right: string[]) {
  if (left.length !== right.length) return false;
  const rightSet = new Set(right);
  return left.every((item) => rightSet.has(item));
}

function permissionLabel(permission: string) {
  return permissionLabels[permission] ?? permission.replaceAll("_", " ");
}

function isEditablePermission(permission: string) {
  return editablePermissionIds.has(permission);
}

function isLockedPermission(role: CroxPlatformRole, permission: string) {
  return (
    (role === "admin" || role === "super_admin") &&
    permission === "admin:manage_roles"
  );
}
