from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.operations import AuditLog


async def record_audit_log(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    user_id: str | None = None,
    username: str | None = None,
    resource_id: str | None = None,
    ip_address: str | None = None,
    status: str = "success",
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        status=status,
        details=details or {},
    )
    db.add(entry)
    await db.flush()
    return entry
