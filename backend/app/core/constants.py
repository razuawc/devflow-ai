from enum import Enum
from typing import Final

class SystemRoles(str, Enum):
    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"
    CUSTOMER = "customer"

class Permissions(str, Enum):
    USER_CREATE = "user:create"
    USER_READ = "user:read"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_IMPERSONATE = "user:impersonate"
    ORG_CREATE = "org:create"
    ORG_READ = "org:read"
    ORG_UPDATE = "org:update"
    ORG_DELETE = "org:delete"
    SUBSCRIPTION_READ = "subscription:read"
    SUBSCRIPTION_UPDATE = "subscription:update"
    SUBSCRIPTION_DELETE = "subscription:delete"
    BILLING_READ = "billing:read"
    BILLING_MANAGE = "billing:manage"
    AI_CHAT = "ai:chat"
    AI_SUMMARIZE = "ai:summarize"
    AI_GENERATE = "ai:generate"
    AI_REPORTS = "ai:reports"
    API_KEY_CREATE = "api_key:create"
    API_KEY_READ = "api_key:read"
    API_KEY_REVOKE = "api_key:revoke"
    AUDIT_READ = "audit:read"
    FEATURE_FLAG_MANAGE = "feature_flag:manage"
    ADMIN_PANEL = "admin:panel"
    SYSTEM_HEALTH = "system:health"
    TEAM_MANAGE = "team:manage"
    ROLE_MANAGE = "role:manage"
    WEBHOOK_MANAGE = "webhook:manage"

ROLE_PERMISSIONS: dict[SystemRoles, list[str]] = {
    SystemRoles.SUPER_ADMIN: [p.value for p in Permissions],
    SystemRoles.ORG_ADMIN: [
        Permissions.USER_CREATE.value, Permissions.USER_READ.value,
        Permissions.USER_UPDATE.value, Permissions.USER_DELETE.value,
        Permissions.ORG_READ.value, Permissions.ORG_UPDATE.value,
        Permissions.SUBSCRIPTION_READ.value, Permissions.SUBSCRIPTION_UPDATE.value,
        Permissions.BILLING_READ.value, Permissions.BILLING_MANAGE.value,
        Permissions.AI_CHAT.value, Permissions.AI_SUMMARIZE.value,
        Permissions.AI_GENERATE.value, Permissions.AI_REPORTS.value,
        Permissions.API_KEY_CREATE.value, Permissions.API_KEY_READ.value,
        Permissions.API_KEY_REVOKE.value, Permissions.AUDIT_READ.value,
        Permissions.TEAM_MANAGE.value, Permissions.ROLE_MANAGE.value,
    ],
    SystemRoles.MANAGER: [
        Permissions.USER_CREATE.value, Permissions.USER_READ.value,
        Permissions.USER_UPDATE.value, Permissions.ORG_READ.value,
        Permissions.SUBSCRIPTION_READ.value,
        Permissions.AI_CHAT.value, Permissions.AI_SUMMARIZE.value,
        Permissions.AI_GENERATE.value, Permissions.AI_REPORTS.value,
        Permissions.API_KEY_READ.value, Permissions.AUDIT_READ.value,
        Permissions.TEAM_MANAGE.value,
    ],
    SystemRoles.EMPLOYEE: [
        Permissions.USER_READ.value, Permissions.ORG_READ.value,
        Permissions.AI_CHAT.value, Permissions.AI_SUMMARIZE.value,
        Permissions.AI_GENERATE.value,
    ],
    SystemRoles.CUSTOMER: [
        Permissions.AI_CHAT.value, Permissions.AI_SUMMARIZE.value,
    ],
}

class SubscriptionTier(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"

class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"

class AIRequestType(str, Enum):
    CHAT = "chat"
    SUMMARIZE = "summarize"
    GENERATE = "generate"
    REPORT = "report"
    EMBED = "embed"
    WORKFLOW = "workflow"

class AuditAction(str, Enum):
    LOGIN_SUCCESS = "login.success"
    LOGIN_FAILED = "login.failed"
    LOGOUT = "logout"
    PASSWORD_RESET = "password.reset"
    PASSWORD_CHANGE = "password.change"
    MFA_ENABLE = "mfa.enable"
    MFA_DISABLE = "mfa.disable"
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    ORG_CREATED = "org.created"
    ORG_UPDATED = "org.updated"
    SUBSCRIPTION_CHANGED = "subscription.changed"
    BILLING_UPDATED = "billing.updated"
    API_KEY_CREATED = "api_key.created"
    API_KEY_REVOKED = "api_key.revoked"
    AI_REQUEST = "ai.request"
    SETTINGS_CHANGED = "settings.changed"
    ROLE_CHANGED = "role.changed"
    EXPORT_DATA = "export.data"

FEATURE_FLAG_DEFAULTS: Final[dict[str, bool]] = {
    "ai_chat": True,
    "ai_summarization": True,
    "ai_content_generator": True,
    "ai_reports": True,
    "semantic_search": True,
    "workflow_automation": True,
    "api_access": True,
    "webhooks": True,
}
