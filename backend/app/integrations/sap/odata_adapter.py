import asyncio
import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.sap.base import (
    SAPAdapterInterface,
    SAPCollectionResult,
    SAPConnectionError,
    SAPHealthResult,
)

logger = get_logger(__name__)


class RealSAPODataAdapter(SAPAdapterInterface):
    """
    Read-only SAP S/4HANA OData v2/v4 adapter.
    Credentials are read solely from environment configuration and never logged or serialized.
    """

    adapter_mode = "odata"
    is_simulated = False
    data_source = "sap_odata"

    def __init__(
        self,
        *,
        base_url: str,
        sap_client: str,
        auth_type: str,
        timeout_seconds: int,
        max_retries: int,
        mm_service_path: str,
        pp_service_path: str,
        pm_service_path: str,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.sap_client = sap_client
        self.auth_type = auth_type
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.mm_service_path = mm_service_path.rstrip("/")
        self.pp_service_path = pp_service_path.rstrip("/")
        self.pm_service_path = pm_service_path.rstrip("/")

    def _build_auth_and_headers(self) -> tuple[tuple[str, str] | None, dict[str, str]]:
        settings = get_settings()
        headers = {
            "Accept": "application/json",
            "sap-client": self.sap_client,
        }
        auth: tuple[str, str] | None = None
        if self.auth_type == "basic":
            if not settings.sap_username or not settings.sap_password:
                raise SAPConnectionError(
                    "SAP Basic credentials (SAP_USERNAME / SAP_PASSWORD) are not configured.",
                    status_code=503,
                )
            auth = (settings.sap_username, settings.sap_password)
        elif self.auth_type == "api_key":
            if not settings.sap_api_key:
                raise SAPConnectionError(
                    "SAP API key (SAP_API_KEY) is not configured.",
                    status_code=503,
                )
            headers["APIKey"] = settings.sap_api_key
        elif self.auth_type == "oauth2":
            if not settings.sap_api_key:
                raise SAPConnectionError(
                    "SAP OAuth2 bearer token (SAP_API_KEY) is not configured.",
                    status_code=503,
                )
            headers["Authorization"] = f"Bearer {settings.sap_api_key}"
        return auth, headers

    async def _odata_get(
        self,
        service_path: str,
        entity_set: str,
        *,
        limit: int = 25,
        offset: int = 0,
        odata_filter: str | None = None,
    ) -> SAPCollectionResult:
        auth, headers = self._build_auth_and_headers()
        url = f"{self.base_url}{service_path}/{entity_set}"
        params: dict[str, Any] = {
            "$format": "json",
            "$top": limit,
            "$skip": offset,
        }
        if odata_filter:
            params["$filter"] = odata_filter

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.get(url, params=params, headers=headers, auth=auth)
                if resp.status_code >= 500 and attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (2**attempt))
                    continue
                if resp.status_code >= 400:
                    raise SAPConnectionError(
                        f"SAP OData returned HTTP {resp.status_code} for {entity_set}.",
                        status_code=502,
                    )
                payload = resp.json()
                # Support both OData v2 (d.results) and OData v4 (value)
                if "value" in payload and isinstance(payload["value"], list):
                    items = payload["value"]
                    total = int(payload.get("@odata.count", len(items)))
                elif isinstance(payload.get("d"), dict):
                    items = payload["d"].get("results", [])
                    total = int(payload["d"].get("__count", len(items)))
                else:
                    raise SAPConnectionError("Unexpected SAP OData response envelope.", status_code=502)

                return SAPCollectionResult(
                    items=items,
                    total=total,
                    limit=limit,
                    offset=offset,
                    is_simulated=False,
                    data_source="sap_odata",
                )
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                last_error = exc
                logger.warning("sap_odata_retry", attempt=attempt + 1, error=type(exc).__name__)
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (2**attempt))

        raise SAPConnectionError(
            f"SAP OData request failed after retries: {type(last_error).__name__}",
            status_code=504,
        )

    async def health_check(self) -> SAPHealthResult:
        start = time.perf_counter()
        try:
            auth, headers = self._build_auth_and_headers()
            url = f"{self.base_url}{self.mm_service_path}/$metadata"
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                resp = await client.get(url, headers=headers, auth=auth)
            latency = int((time.perf_counter() - start) * 1000)
            if resp.status_code < 400:
                return SAPHealthResult(
                    status="healthy",
                    adapter_mode="odata",
                    is_simulated=False,
                    data_source="sap_odata",
                    base_url=self.base_url,
                    latency_ms=latency,
                    message="Connected to SAP S/4HANA OData service.",
                )
            return SAPHealthResult(
                status="unhealthy",
                adapter_mode="odata",
                is_simulated=False,
                data_source="sap_odata",
                base_url=self.base_url,
                latency_ms=latency,
                message=f"SAP OData returned HTTP {resp.status_code}.",
            )
        except Exception as exc:
            latency = int((time.perf_counter() - start) * 1000)
            return SAPHealthResult(
                status="unhealthy",
                adapter_mode="odata",
                is_simulated=False,
                data_source="sap_odata",
                base_url=self.base_url,
                latency_ms=latency,
                message=str(exc),
            )

    async def get_materials(
        self, search: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        flt = f"substringof('{search}', Material)" if search else None
        return await self._odata_get(
            self.mm_service_path, "A_Product", limit=limit, offset=offset, odata_filter=flt
        )

    async def get_inventory(
        self,
        material_id: str | None = None,
        plant: str | None = None,
        low_stock_only: bool = False,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        clauses: list[str] = []
        if material_id:
            clauses.append(f"Material eq '{material_id}'")
        if plant:
            clauses.append(f"Plant eq '{plant}'")
        flt = " and ".join(clauses) if clauses else None
        return await self._odata_get(
            self.mm_service_path, "A_MatlStkInAcctMod", limit=limit, offset=offset, odata_filter=flt
        )

    async def get_purchase_orders(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._odata_get(self.mm_service_path, "A_PurchaseOrder", limit=limit, offset=offset)

    async def get_goods_receipts(
        self, po_number: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        flt = f"PurchaseOrder eq '{po_number}'" if po_number else None
        return await self._odata_get(
            self.mm_service_path, "A_MaterialDocumentItem", limit=limit, offset=offset, odata_filter=flt
        )

    async def get_material_movements(
        self, material_id: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        flt = f"Material eq '{material_id}'" if material_id else None
        return await self._odata_get(
            self.mm_service_path, "A_MaterialDocumentItem", limit=limit, offset=offset, odata_filter=flt
        )

    async def get_production_orders(
        self, status: str | None = None, plant: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        flt = f"ProductionPlant eq '{plant}'" if plant else None
        return await self._odata_get(
            self.pp_service_path, "A_ProductionOrder_2", limit=limit, offset=offset, odata_filter=flt
        )

    async def get_equipment(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._odata_get(self.pm_service_path, "Equipment", limit=limit, offset=offset)

    async def get_maintenance_notifications(
        self, priority: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        return await self._odata_get(
            self.pm_service_path, "MaintenanceNotification", limit=limit, offset=offset
        )

    async def get_maintenance_orders(
        self,
        status: str | None = None,
        equipment_id: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        flt = f"Equipment eq '{equipment_id}'" if equipment_id else None
        return await self._odata_get(
            self.pm_service_path, "MaintenanceOrder", limit=limit, offset=offset, odata_filter=flt
        )
