import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.sap.base import (
    SAPAdapterInterface,
    SAPCollectionResult,
    SAPConnectionError,
    SAPHealthResult,
)
from app.integrations.sap.mock_adapter import MockSAPAdapter
from app.integrations.sap.odata_adapter import RealSAPODataAdapter
from app.models.sap import IntegrationLog, SAPConfiguration

T = TypeVar("T")


async def get_active_sap_config(db: AsyncSession) -> SAPConfiguration | None:
    stmt = select(SAPConfiguration).where(SAPConfiguration.is_active.is_(True)).limit(1)
    return (await db.execute(stmt)).scalar_one_or_none()


def build_sap_adapter(cfg: SAPConfiguration | None = None) -> SAPAdapterInterface:
    settings = get_settings()
    mode = cfg.adapter_mode if cfg else settings.sap_adapter_mode
    if mode == "odata":
        return RealSAPODataAdapter(
            base_url=cfg.base_url if cfg else settings.sap_base_url,
            sap_client=cfg.sap_client if cfg else settings.sap_client,
            auth_type=cfg.auth_type if cfg else settings.sap_auth_type,
            timeout_seconds=cfg.timeout_seconds if cfg else settings.sap_timeout_seconds,
            max_retries=cfg.max_retries if cfg else settings.sap_max_retries,
            mm_service_path=cfg.mm_service_path if cfg else settings.sap_mm_service_path,
            pp_service_path=cfg.pp_service_path if cfg else settings.sap_pp_service_path,
            pm_service_path=cfg.pm_service_path if cfg else settings.sap_pm_service_path,
        )
    return MockSAPAdapter(base_url=cfg.base_url if cfg else "mock://sap-s4hana-dev")


class SAPService:
    """Service layer wrapping SAP adapters with IntegrationLog persistence."""

    def __init__(self, db: AsyncSession, user_id: str | None = None) -> None:
        self.db = db
        self.user_id = user_id

    async def _execute_logged(
        self,
        domain: str,
        endpoint: str,
        fn: Callable[[SAPAdapterInterface], Awaitable[T]],
    ) -> T:
        cfg = await get_active_sap_config(self.db)
        adapter = build_sap_adapter(cfg)
        start = time.perf_counter()
        try:
            result = await fn(adapter)
            latency = int((time.perf_counter() - start) * 1000)
            self.db.add(
                IntegrationLog(
                    config_id=cfg.id if cfg else None,
                    domain=domain,
                    endpoint=endpoint,
                    method="GET",
                    status_code=200,
                    is_simulated=adapter.is_simulated,
                    latency_ms=latency,
                    success=True,
                    requested_by_id=self.user_id,
                )
            )
            await self.db.commit()
            return result
        except SAPConnectionError as exc:
            latency = int((time.perf_counter() - start) * 1000)
            self.db.add(
                IntegrationLog(
                    config_id=cfg.id if cfg else None,
                    domain=domain,
                    endpoint=endpoint,
                    method="GET",
                    status_code=exc.status_code,
                    is_simulated=adapter.is_simulated,
                    latency_ms=latency,
                    success=False,
                    error_detail=str(exc),
                    requested_by_id=self.user_id,
                )
            )
            await self.db.commit()
            raise

    async def check_health(self) -> SAPHealthResult:
        cfg = await get_active_sap_config(self.db)
        adapter = build_sap_adapter(cfg)
        res = await adapter.health_check()
        if cfg:
            cfg.last_health_status = res.status
            cfg.last_checked_at = datetime.now(UTC)
            self.db.add(
                IntegrationLog(
                    config_id=cfg.id,
                    domain="HEALTH",
                    endpoint="/sap/health",
                    method="GET",
                    status_code=200 if res.status == "healthy" else 503,
                    is_simulated=res.is_simulated,
                    latency_ms=res.latency_ms,
                    success=res.status == "healthy",
                    error_detail=None if res.status == "healthy" else res.message,
                    requested_by_id=self.user_id,
                )
            )
            await self.db.commit()
        return res

    async def get_materials(
        self, search: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "MM", "/sap/materials", lambda a: a.get_materials(search=search, limit=limit, offset=offset)
        )

    async def get_inventory(
        self,
        material_id: str | None = None,
        plant: str | None = None,
        low_stock_only: bool = False,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "MM",
            "/sap/inventory",
            lambda a: a.get_inventory(
                material_id=material_id,
                plant=plant,
                low_stock_only=low_stock_only,
                limit=limit,
                offset=offset,
            ),
        )

    async def get_purchase_orders(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "MM",
            "/sap/purchase-orders",
            lambda a: a.get_purchase_orders(status=status, limit=limit, offset=offset),
        )

    async def get_production_orders(
        self, status: str | None = None, plant: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "PP",
            "/sap/production-orders",
            lambda a: a.get_production_orders(status=status, plant=plant, limit=limit, offset=offset),
        )

    async def get_equipment(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "PM", "/sap/equipment", lambda a: a.get_equipment(status=status, limit=limit, offset=offset)
        )

    async def get_maintenance_orders(
        self,
        status: str | None = None,
        equipment_id: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        return await self._execute_logged(
            "PM",
            "/sap/maintenance-orders",
            lambda a: a.get_maintenance_orders(
                status=status, equipment_id=equipment_id, limit=limit, offset=offset
            ),
        )
