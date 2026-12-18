from enum import StrEnum


class RoleName(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    ENGINEER = "engineer"
    VIEWER = "viewer"


class PermissionCode(StrEnum):
    USERS_READ = "users:read"
    USERS_WRITE = "users:write"
    AUDIT_READ = "audit:read"
    DOCS_READ = "documents:read"
    DOCS_WRITE = "documents:write"
    DOCS_DELETE = "documents:delete"
    DOCS_VERIFY = "documents:verify"
    RAG_QUERY = "rag:query"
    SAP_READ = "sap:read"
    SAP_CONFIG = "sap:config"
    AGENTS_RUN = "agents:run"
    AGENTS_APPROVE = "agents:approve"
    ANALYTICS_READ = "analytics:read"
    REPORTS_GENERATE = "reports:generate"
    SETTINGS_WRITE = "settings:write"


ROLE_PERMISSIONS: dict[RoleName, list[PermissionCode]] = {
    RoleName.ADMIN: list(PermissionCode),
    RoleName.MANAGER: [
        PermissionCode.USERS_READ,
        PermissionCode.AUDIT_READ,
        PermissionCode.DOCS_READ,
        PermissionCode.DOCS_WRITE,
        PermissionCode.DOCS_DELETE,
        PermissionCode.DOCS_VERIFY,
        PermissionCode.RAG_QUERY,
        PermissionCode.SAP_READ,
        PermissionCode.AGENTS_RUN,
        PermissionCode.AGENTS_APPROVE,
        PermissionCode.ANALYTICS_READ,
        PermissionCode.REPORTS_GENERATE,
    ],
    RoleName.ENGINEER: [
        PermissionCode.DOCS_READ,
        PermissionCode.DOCS_WRITE,
        PermissionCode.DOCS_VERIFY,
        PermissionCode.RAG_QUERY,
        PermissionCode.SAP_READ,
        PermissionCode.AGENTS_RUN,
        PermissionCode.ANALYTICS_READ,
        PermissionCode.REPORTS_GENERATE,
    ],
    RoleName.VIEWER: [
        PermissionCode.DOCS_READ,
        PermissionCode.RAG_QUERY,
        PermissionCode.SAP_READ,
        PermissionCode.ANALYTICS_READ,
    ],
}

ROLE_DESCRIPTIONS: dict[RoleName, str] = {
    RoleName.ADMIN: "Full platform administration, user roles, SAP settings, and security governance.",
    RoleName.MANAGER: "Operational oversight, document verification/deletion, agent approvals, and audits.",
    RoleName.ENGINEER: "Upload & verify technical documents, query AI agents, inspect SAP & analytics, generate reports.",
    RoleName.VIEWER: "Read-only access to authorized documents, AI Q&A, SAP operational views, and dashboards.",
}
