import math
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import AuthenticatedUser, get_current_auth, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.integrations.sap.service import SAPService
from app.models.operations import AuditLog, Notification, SystemSetting
from app.models.sap import IntegrationLog
from app.schemas.common import PaginatedResponse
from app.schemas.operations import (
    AuditLogResponse,
    NotificationResponse,
    SystemSettingsUpdateRequest,
)
from app.services.audit_service import record_audit_log

router = APIRouter(tags=["Operations, Notifications & Audit"])


@router.get("/notifications", response_model=dict[str, Any])
async def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    cond = (Notification.user_id == auth.user.id) | (Notification.user_id.is_(None))
    total = (await db.execute(select(func.count(Notification.id)).where(cond))).scalar_one()
    unread_count = (
        await db.execute(select(func.count(Notification.id)).where(cond, Notification.is_read.is_(False)))
    ).scalar_one()
    rows = (
        (
            await db.execute(
                select(Notification)
                .where(cond)
                .order_by(Notification.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [NotificationResponse.model_validate(r) for r in rows],
        "total": total,
        "unread_count": unread_count,
        "page": page,
        "page_size": page_size,
        "pages": math.ceil(total / page_size) if total else 0,
    }


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: str,
    auth: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    notif = (
        await db.execute(select(Notification).where(Notification.id == notification_id))
    ).scalar_one_or_none()
    if not notif or (notif.user_id is not None and notif.user_id != auth.user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    notif.is_read = True
    await db.commit()
    await db.refresh(notif)
    return NotificationResponse.model_validate(notif)


@router.post("/notifications/check-alerts", response_model=list[NotificationResponse])
async def evaluate_operational_alerts(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationResponse]:
    created: list[Notification] = []
    sap = SAPService(db, auth.user.id)
    low_stock = await sap.get_inventory(low_stock_only=True, limit=50)
    for item in low_stock.items:
        notif = Notification(
            user_id=None,
            category="low_stock",
            severity="warning" if item["stock_status"] == "LOW_STOCK" else "critical",
            title=f"Low Stock Alert: {item['material_id']} ({item['material_name']})",
            message=(
                f"Available quantity {item['available_qty']} {item['uom']} is below reorder point "
                f"{item['reorder_point']} {item['uom']} at {item['plant']} (Source: {low_stock.data_source})."
            ),
            source="sap_mm_monitor",
            metadata_json=item,
        )
        db.add(notif)
        created.append(notif)

    recent_failures = (
        (
            await db.execute(
                select(IntegrationLog)
                .where(IntegrationLog.success.is_(False))
                .order_by(IntegrationLog.created_at.desc())
                .limit(3)
            )
        )
        .scalars()
        .all()
    )
    for fail in recent_failures:
        notif = Notification(
            user_id=None,
            category="integration_failure",
            severity="critical",
            title=f"SAP Integration Failure ({fail.domain})",
            message=f"Endpoint {fail.endpoint} failed with HTTP {fail.status_code}: {fail.error_detail}",
            source="sap_integration_monitor",
            metadata_json={"log_id": fail.id, "domain": fail.domain},
        )
        db.add(notif)
        created.append(notif)

    await db.commit()
    for c in created:
        await db.refresh(c)
    return [NotificationResponse.model_validate(c) for c in created]


@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.AUDIT_READ)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AuditLogResponse]:
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc())
    count_stmt = select(func.count(AuditLog.id))
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"%{action}%"))
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
        count_stmt = count_stmt.where(AuditLog.resource_type == resource_type)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return PaginatedResponse(
        items=[AuditLogResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/settings", response_model=dict[str, Any])
async def get_system_settings(
    _: AuthenticatedUser = Depends(get_current_auth),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(SystemSetting))).scalars().all()
    return {row.key: row.value_json for row in rows}


@router.patch("/settings", response_model=dict[str, Any])
async def update_system_settings(
    payload: SystemSettingsUpdateRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SETTINGS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_none=True)
    ai_row = (
        await db.execute(select(SystemSetting).where(SystemSetting.key == "ai_config"))
    ).scalar_one_or_none()
    ocr_row = (
        await db.execute(select(SystemSetting).where(SystemSetting.key == "ocr_config"))
    ).scalar_one_or_none()

    if ai_row:
        ai_val = dict(ai_row.value_json)
        for k in (
            "llm_provider",
            "llm_model",
            "embedding_provider",
            "default_chunk_size",
            "default_chunk_overlap",
            "rag_top_k",
            "rag_min_score",
        ):
            if k in updates:
                ai_val[k] = updates[k]
        ai_row.value_json = ai_val

    if ocr_row and "ocr_provider" in updates:
        ocr_val = dict(ocr_row.value_json)
        ocr_val["ocr_provider"] = updates["ocr_provider"]
        ocr_row.value_json = ocr_val

    await record_audit_log(
        db,
        action="settings.updated",
        resource_type="system_setting",
        user_id=auth.user.id,
        username=auth.user.username,
        details=updates,
    )
    await db.commit()
    rows = (await db.execute(select(SystemSetting))).scalars().all()
    return {row.key: row.value_json for row in rows}
