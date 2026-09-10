from enum import StrEnum


class AuthzFeature(StrEnum):
    ISSUE = "issue"
    ISSUE_REQUEST = "issue_request"
    MODERATION = "moderation"
    ADMIN = "admin"


class AuthzAction(StrEnum):
    VIEW = "view"
    CREATE = "create"
    VIEW_OWN = "view_own"
    VIEW_QUEUE = "view_queue"
    REVIEW_ISSUE_REQUEST = "review_issue_request"
    ASSIGN_REVIEWER = "assign_reviewer"
    AUTO_APPROVE = "auto_approve"
    MANAGE_ROLES = "manage_roles"
    VIEW_AUDIT = "view_audit"
