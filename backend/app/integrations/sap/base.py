from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class SAPConnectionError(Exception):
    """Raised when SAP OData connectivity or request validation fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class SAPCollectionResult:
    items: list[dict[str, Any]]
    total: int
    limit: int
    offset: int
    is_simulated: bool
    data_source: str


@dataclass
class SAPHealthResult:
    status: str
    adapter_mode: str
    is_simulated: bool
    data_source: str
    base_url: str
    latency_ms: int
    message: str


class SAPAdapterInterface(ABC):
    """Common read-only SAP ERP adapter contract."""

    adapter_mode: str
    is_simulated: bool
    data_source: str

    @abstractmethod
    async def health_check(self) -> SAPHealthResult: ...

    @abstractmethod
    async def get_materials(
        self, search: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_inventory(
        self,
        material_id: str | None = None,
        plant: str | None = None,
        low_stock_only: bool = False,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_purchase_orders(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_goods_receipts(
        self, po_number: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_material_movements(
        self, material_id: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_production_orders(
        self, status: str | None = None, plant: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_equipment(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_maintenance_notifications(
        self, priority: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult: ...

    @abstractmethod
    async def get_maintenance_orders(
        self,
        status: str | None = None,
        equipment_id: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult: ...
