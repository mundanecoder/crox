import ast
import unittest
from dataclasses import dataclass
from pathlib import Path


API_DIR = Path(__file__).resolve().parents[1] / "crox"
HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete"})

PUBLIC_ROUTES = frozenset(
    {
        ("issues/router.py", "get_issue"),
        ("issues/router.py", "list_issue_challenges"),
        ("issues/router.py", "list_issue_comments"),
        ("issues/router.py", "list_issue_video_updates"),
        ("issues/router.py", "list_issues"),
        ("main.py", "health"),
        ("media/router.py", "redirect_public_evidence"),
        ("media/router.py", "redirect_public_issue_primary_image"),
        ("news/router.py", "list_news"),
        ("users/router.py", "get_public_profile"),
        ("video_updates/router.py", "list_video_updates"),
        ("webhooks/router.py", "handle_clerk_webhook"),
    }
)

AUTH_ONLY_ROUTES = frozenset(
    {
        ("issue_requests/router.py", "create_issue_request_attachment"),
        ("issue_requests/router.py", "create_issue_request_attachment_download_url"),
        ("issue_requests/router.py", "create_issue_request_attachment_upload_url"),
        ("issue_requests/router.py", "delete_issue_request_attachment"),
        ("issue_requests/router.py", "delete_issue_request"),
        ("issue_requests/router.py", "create_issue_request_attachment_replacement"),
        ("issue_requests/router.py", "request_issue_request_attachment_removal"),
        ("issues/router.py", "get_issue_engagement"),
        ("issues/router.py", "get_issue_signals"),
        ("issues/router.py", "create_issue_comment"),
        ("issues/router.py", "create_issue_challenge"),
        ("issues/router.py", "create_issue_help_application"),
        ("issues/router.py", "delete_issue_comment"),
        ("issues/router.py", "report_issue"),
        ("issues/router.py", "report_issue_comment"),
        ("issues/router.py", "create_issue_signal"),
        ("issues/router.py", "create_issue_video_update"),
        ("issues/router.py", "create_issue_video_update_upload_url"),
        ("issues/router.py", "list_moderation_issues"),
        ("issues/router.py", "update_moderation_issue_room_policy"),
        ("issues/router.py", "update_moderation_issue_status"),
        ("moderators/router.py", "accept_moderator_invitation"),
        ("moderators/router.py", "get_moderator_invitation"),
        ("issues/router.py", "support_issue_comment"),
        ("issues/router.py", "support_issue_evidence"),
        ("issue_requests/router.py", "get_issue_request"),
        ("issue_requests/router.py", "list_issue_request_attachments"),
        ("issue_requests/router.py", "update_issue_request_attachment"),
        ("issues/router.py", "mark_issue_affected"),
        ("issues/router.py", "unmark_issue_affected"),
        ("issues/router.py", "unsupport_issue_comment"),
        ("issues/router.py", "unsupport_issue_evidence"),
        ("issues/router.py", "unwatch_issue"),
        ("issue_requests/router.py", "update_issue_request"),
        ("issues/router.py", "watch_issue"),
        ("issue_requests/router.py", "upload_issue_request_attachment"),
        ("notifications/router.py", "list_notifications"),
        ("notifications/router.py", "mark_all_notifications_read"),
        ("notifications/router.py", "mark_notification_read"),
        ("participation/router.py", "get_my_participation"),
        ("participation/router.py", "list_my_participation_ledger"),
        ("users/router.py", "acknowledge_article_19_comment"),
        ("users/router.py", "complete_onboarding"),
        ("users/router.py", "create_profile_contact_request"),
        ("users/router.py", "follow_profile"),
        ("users/router.py", "get_profile_relationship"),
        ("users/router.py", "list_my_profile_contact_requests"),
        ("users/router.py", "get_me"),
        ("users/router.py", "unfollow_profile"),
        ("users/router.py", "update_settings"),
        ("video_updates/router.py", "finalize_video_update"),
        ("video_updates/router.py", "delete_my_video_update"),
        ("video_updates/router.py", "list_my_video_updates"),
        ("video_updates/router.py", "report_video_update"),
    }
)

PERMISSION_ROUTES = frozenset(
    {
        ("admin/router.py", "admin_ping"),
        ("admin/router.py", "create_moderator_invitation"),
        ("admin/router.py", "list_role_catalog"),
        ("admin/router.py", "list_moderator_invitations"),
        ("admin/router.py", "list_user_restriction_history"),
        ("admin/router.py", "list_users"),
        ("admin/router.py", "review_moderator_invitation"),
        ("admin/router.py", "update_role_permissions"),
        ("admin/router.py", "update_user_clip_upload_access"),
        ("admin/router.py", "update_user_restriction"),
        ("admin/router.py", "update_user_platform_role"),
        ("issue_requests/router.py", "create_issue_request"),
        ("issue_requests/router.py", "assign_issue_request_reviewer"),
        ("issue_requests/router.py", "approve_issue_request_attachment_removal"),
        ("issue_requests/router.py", "force_remove_issue_request_attachment"),
        ("issue_requests/router.py", "list_issue_request_review_queue"),
        ("issue_requests/router.py", "list_issue_request_reviewers"),
        ("issue_requests/router.py", "list_my_issue_requests"),
        ("issue_requests/router.py", "deny_issue_request_attachment_removal"),
        ("issue_requests/router.py", "hide_issue_request_attachment"),
        ("issues/router.py", "list_issue_comment_review_queue"),
        ("issues/router.py", "list_issue_challenge_review_queue"),
        ("issues/router.py", "list_issue_help_application_review_queue"),
        ("issues/router.py", "list_content_report_review_queue"),
        ("issues/router.py", "apply_content_report_target_action"),
        ("issues/router.py", "create_issue_help_assignment"),
        ("issues/router.py", "review_content_report"),
        ("issues/router.py", "review_issue_comment"),
        ("issues/router.py", "review_issue_challenge"),
        ("issues/router.py", "review_issue_help_application"),
        ("issue_requests/router.py", "review_issue_request"),
        ("issue_requests/router.py", "review_issue_request_attachment"),
        ("issue_requests/router.py", "restore_issue_request_attachment"),
        ("moderation/router.py", "moderation_ping"),
        ("news/router.py", "ingest_news"),
        ("video_updates/router.py", "delete_video_update"),
        ("video_updates/router.py", "list_video_update_review_queue"),
        ("video_updates/router.py", "review_video_update"),
    }
)

AUTH_DEPENDENCIES = frozenset(
    {
        "get_current_user",
        "get_unrestricted_current_user",
        "get_actor_context",
        "get_unrestricted_actor_context",
    }
)
PERMISSION_DEPENDENCIES = frozenset(
    {
        "require_permission",
        "require_unrestricted_permission",
        "require_admin",
        "require_moderator",
    }
)


@dataclass(frozen=True)
class RouteHandler:
    file: str
    name: str
    lineno: int
    dependency_names: frozenset[str]

    @property
    def key(self) -> tuple[str, str]:
        return (self.file, self.name)


def _is_route_decorator(node: ast.expr) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (
        isinstance(func, ast.Attribute)
        and func.attr in HTTP_METHODS
        and isinstance(func.value, ast.Name)
        and func.value.id in {"app", "router"}
    )


def _depends_name(node: ast.expr) -> str | None:
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    is_depends = (isinstance(func, ast.Name) and func.id == "Depends") or (
        isinstance(func, ast.Attribute) and func.attr == "Depends"
    )
    if not is_depends or not node.args:
        return None
    target = node.args[0]
    if isinstance(target, ast.Name):
        return target.id
    if (
        isinstance(target, ast.Call)
        and isinstance(target.func, ast.Name)
        and target.func.id in PERMISSION_DEPENDENCIES
    ):
        return target.func.id
    return None


def _route_handlers() -> list[RouteHandler]:
    handlers: list[RouteHandler] = []
    for path in sorted(API_DIR.rglob("*.py")):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not any(_is_route_decorator(dec) for dec in node.decorator_list):
                continue

            deps = set()
            for default in (*node.args.defaults, *node.args.kw_defaults):
                if default is None:
                    continue
                dep = _depends_name(default)
                if dep:
                    deps.add(dep)

            handlers.append(
                RouteHandler(
                    file=path.relative_to(API_DIR).as_posix(),
                    name=node.name,
                    lineno=node.lineno,
                    dependency_names=frozenset(deps),
                )
            )
    return handlers


class RouteAuthPolicyTest(unittest.TestCase):
    def test_every_route_is_classified(self) -> None:
        expected = PUBLIC_ROUTES | AUTH_ONLY_ROUTES | PERMISSION_ROUTES
        found = {handler.key for handler in _route_handlers()}

        self.assertEqual(found - expected, set())
        self.assertEqual(expected - found, set())

    def test_auth_only_routes_have_auth_dependency(self) -> None:
        missing = [
            handler
            for handler in _route_handlers()
            if handler.key in AUTH_ONLY_ROUTES
            and not (handler.dependency_names & AUTH_DEPENDENCIES)
        ]

        self.assertEqual(missing, [])

    def test_permission_routes_have_permission_dependency(self) -> None:
        missing = [
            handler
            for handler in _route_handlers()
            if handler.key in PERMISSION_ROUTES
            and not (handler.dependency_names & PERMISSION_DEPENDENCIES)
        ]

        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
