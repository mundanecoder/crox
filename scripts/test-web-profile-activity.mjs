import { readFileSync } from "node:fs";

const profilePage = readFileSync("apps/web/src/app/(app)/profile/page.tsx", "utf8");
const publicProfilePage = readFileSync(
  "apps/web/src/app/(app)/profiles/[handle]/page.tsx",
  "utf8",
);
const usersLib = readFileSync("apps/web/src/lib/crox-users.ts", "utf8");

const failures = [];

if (!profilePage.includes("listMyIssueRequests")) {
  failures.push("Private /profile must load the signed-in user's issue requests.");
}

if (!profilePage.includes("/requests/${request.id}")) {
  failures.push("Private /profile issue request rows must link to request details.");
}

if (!profilePage.includes("/issues/${publishedIssue.slug}")) {
  failures.push("Approved profile activity should link to the published issue room.");
}

if (!profilePage.includes("Decision reason")) {
  failures.push("Rejected profile activity should show the moderator decision reason.");
}

if (usersLib.includes("listMyIssueRequests")) {
  failures.push("Public profile data must not include private issue-request loading.");
}

if (!publicProfilePage.includes("issue.creator_user_id === profile.id")) {
  failures.push(
    "Public profile issue rooms must match by creator user id, not display handle.",
  );
}

if (publicProfilePage.includes("issue.creator_handle === profile.handle")) {
  failures.push(
    "Public profile issue rooms must not depend on creator_handle visibility.",
  );
}

if (!publicProfilePage.includes('profile.profile_visibility === "private"')) {
  failures.push("Public profile page must branch on private profile visibility.");
}

if (!publicProfilePage.includes("This profile is private")) {
  failures.push("Public profile page must show a clear private-profile state.");
}

if (!publicProfilePage.includes("isPrivate ? [] : await listPublicIssues()")) {
  failures.push("Private profiles must not load public issue rooms for rendering.");
}

if (!publicProfilePage.includes("ProfileFollowButton")) {
  failures.push("Public profile page must expose the follow control for public profiles.");
}

if (!publicProfilePage.includes("initialFollowerCount={profile.follower_count}")) {
  failures.push("Public profile follow control must receive the backend follower count.");
}

if (failures.length > 0) {
  throw new Error(failures.join("\n"));
}

console.log("web profile activity ok");
