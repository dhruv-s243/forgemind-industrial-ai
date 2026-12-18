import math
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.integrations.sap.base import SAPConnectionError
from app.integrations.sap.service import SAPService, build_sap_adapter, get_active_sap_config
from app.models.sap import IntegrationLog, SAPConfiguration
from app.schemas.common import PaginatedResponse
from app.schemas.sap import (
    IntegrationLogResponse,
    SAPConfigResponse,
    SAPConfigUpdateRequest,
    SAPDataEnvelope,
    SAPHealthResponse,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/sap", tags=["SAP ERP Integration"])


@router.get("/health", response_model=SAPHealthResponse)
async def sap_health(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPHealthResponse:
    res = await SAPService(db, auth.user.id).check_health()
    return SAPHealthResponse(
        status=res.status,
        adapter_mode=res.adapter_mode,
        is_simulated=res.is_simulated,
        data_source=res.data_source,
        base_url=res.base_url,
        latency_ms=res.latency_ms,
        message=res.message,
        checked_at=datetime.now(UTC),
    )


@router.get("/config", response_model=list[SAPConfigResponse])
async def get_sap_configs(
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> list[SAPConfigResponse]:
    rows = (
        (await db.execute(select(SAPConfiguration).order_by(SAPConfiguration.created_at.desc())))
        .scalars()
        .all()
    )
    return [SAPConfigResponse.model_validate(r) for r in rows]


@router.post("/config", response_model=SAPConfigResponse)
async def upsert_sap_config(
    payload: SAPConfigUpdateRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_CONFIG)),
    db: AsyncSession = Depends(get_db),
) -> SAPConfigResponse:
    cfg = await get_active_sap_config(db)
    if not cfg:
        cfg = SAPConfiguration(
            name=payload.name,
            adapter_mode=payload.adapter_mode,
            base_url=payload.base_url,
            auth_type=payload.auth_type,
            sap_client=payload.sap_client,
            timeout_seconds=payload.timeout_seconds,
            max_retries=payload.max_retries,
            mm_service_path=payload.mm_service_path,
            pp_service_path=payload.pp_service_path,
            pm_service_path=payload.pm_service_path,
            is_active=True,
        )
        db.add(cfg)
    else:
        cfg.name = payload.name
        cfg.adapter_mode = payload.adapter_mode
        cfg.base_url = payload.base_url
        cfg.auth_type = payload.auth_type
        cfg.sap_client = payload.sap_client
        cfg.timeout_seconds = payload.timeout_seconds
        cfg.max_retries = payload.max_retries
        cfg.mm_service_path = payload.mm_service_path
        cfg.pp_service_path = payload.pp_service_path
        cfg.pm_service_path = payload.pm_service_path

    await record_audit_log(
        db,
        action="sap.config_updated",
        resource_type="sap_configuration",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=cfg.id,
        details={"adapter_mode": payload.adapter_mode, "base_url": payload.base_url},
    )
    await db.commit()
    await db.refresh(cfg)
    return SAPConfigResponse.model_validate(cfg)


@router.post("/config/test", response_model=SAPHealthResponse)
async def test_sap_config(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_CONFIG)),
    db: AsyncSession = Depends(get_db),
) -> SAPHealthResponse:
    cfg = await get_active_sap_config(db)
    adapter = build_sap_adapter(cfg)
    res = await adapter.health_check()
    if cfg:
        cfg.last_health_status = res.status
        cfg.last_checked_at = datetime.now(UTC)
        await db.commit()
    return SAPHealthResponse(
        status=res.status,
        adapter_mode=res.adapter_mode,
        is_simulated=res.is_simulated,
        data_source=res.data_source,
        base_url=res.base_url,
        latency_ms=res.latency_ms,
        message=res.message,
        checked_at=datetime.now(UTC),
    )


def _to_envelope(res) -> SAPDataEnvelope:
    return SAPDataEnvelope(
        items=res.items,
        total=res.total,
        limit=res.limit,
        offset=res.offset,
        is_simulated=res.is_simulated,
        data_source=res.data_source,
    )


@router.get("/materials", response_model=SAPDataEnvelope)
async def list_materials(
    search: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_materials(search=search, limit=limit, offset=offset)
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/inventory", response_model=SAPDataEnvelope)
async def list_inventory(
    material_id: str | None = Query(default=None),
    plant: str | None = Query(default=None),
    low_stock_only: bool = Query(default=False),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_inventory(
            material_id=material_id,
            plant=plant,
            low_stock_only=low_stock_only,
            limit=limit,
            offset=offset,
        )
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/purchase-orders", response_model=SAPDataEnvelope)
async def list_purchase_orders(
    po_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_purchase_orders(
            status=po_status, limit=limit, offset=offset
        )
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/production-orders", response_model=SAPDataEnvelope)
async def list_production_orders(
    order_status: str | None = Query(default=None, alias="status"),
    plant: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_production_orders(
            status=order_status, plant=plant, limit=limit, offset=offset
        )
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/maintenance-orders", response_model=SAPDataEnvelope)
async def list_maintenance_orders(
    order_status: str | None = Query(default=None, alias="status"),
    equipment_id: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_maintenance_orders(
            status=order_status, equipment_id=equipment_id, limit=limit, offset=offset
        )
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/equipment", response_model=SAPDataEnvelope)
async def list_equipment(
    eq_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.SAP_READ)),
    db: AsyncSession = Depends(get_db),
) -> SAPDataEnvelope:
    try:
        res = await SAPService(db, auth.user.id).get_equipment(status=eq_status, limit=limit, offset=offset)
        return _to_envelope(res)
    except SAPConnectionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/logs", response_model=PaginatedResponse[IntegrationLogResponse])
async def list_integration_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.AUDIT_READ)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[IntegrationLogResponse]:
    total = (await db.execute(select(func.count(IntegrationLog.id)))).scalar_one()
    rows = (
        (
            await db.execute(
                select(IntegrationLog)
                .order_by(IntegrationLog.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return PaginatedResponse(
        items=[IntegrationLogResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )
