from datetime import UTC, datetime, timedelta
from typing import Any

from app.integrations.sap.base import SAPAdapterInterface, SAPCollectionResult, SAPHealthResult


class MockSAPAdapter(SAPAdapterInterface):
    """
    Simulated SAP S/4HANA ERP adapter for local development and automated testing.
    All records are explicitly flagged as `is_simulated=True` and `data_source="simulated"`.
    """

    adapter_mode = "mock"
    is_simulated = True
    data_source = "simulated"

    def __init__(self, base_url: str = "mock://sap-s4hana-dev") -> None:
        self.base_url = base_url

    def _paginate(self, rows: list[dict[str, Any]], limit: int, offset: int) -> SAPCollectionResult:
        sliced = rows[offset : offset + limit]
        return SAPCollectionResult(
            items=sliced,
            total=len(rows),
            limit=limit,
            offset=offset,
            is_simulated=True,
            data_source="simulated",
        )

    async def health_check(self) -> SAPHealthResult:
        return SAPHealthResult(
            status="healthy",
            adapter_mode=self.adapter_mode,
            is_simulated=True,
            data_source=self.data_source,
            base_url=self.base_url,
            latency_ms=4,
            message="MockSAPAdapter active (simulated industrial dataset).",
        )

    async def get_materials(
        self, search: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        materials = [
            {
                "material_id": "MAT-1001",
                "description": "Titanium Alloy Bar Ti-6Al-4V",
                "material_group": "RAW_METAL",
                "base_uom": "KG",
                "unit_cost_usd": 48.50,
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1002",
                "description": "SKF Precision Angular Bearing 6208-2Z",
                "material_group": "SPARE_PART",
                "base_uom": "EA",
                "unit_cost_usd": 64.00,
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1003",
                "description": "High-Pressure Compressor Seal Kit Viton",
                "material_group": "MAINT_KIT",
                "base_uom": "SET",
                "unit_cost_usd": 215.00,
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1004",
                "description": "Synthetic Compressor Lubricant ISO VG 46",
                "material_group": "LUBRICANT",
                "base_uom": "L",
                "unit_cost_usd": 19.25,
                "plant": "PLT-2000",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1005",
                "description": "Siemens SINAMICS Servo Drive 15kW",
                "material_group": "ELECTRICAL",
                "base_uom": "EA",
                "unit_cost_usd": 1840.00,
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1006",
                "description": "316L Stainless Valve Manifold Assembly",
                "material_group": "COMPONENT",
                "base_uom": "EA",
                "unit_cost_usd": 390.00,
                "plant": "PLT-2000",
                "is_simulated": True,
            },
        ]
        if search:
            q = search.lower()
            materials = [
                m for m in materials if q in m["material_id"].lower() or q in m["description"].lower()
            ]
        return self._paginate(materials, limit, offset)

    async def get_inventory(
        self,
        material_id: str | None = None,
        plant: str | None = None,
        low_stock_only: bool = False,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        stock = [
            {
                "material_id": "MAT-1001",
                "material_name": "Titanium Alloy Bar Ti-6Al-4V",
                "plant": "PLT-1000",
                "storage_location": "SL-RAW1",
                "available_qty": 1420.0,
                "reserved_qty": 240.0,
                "reorder_point": 500.0,
                "uom": "KG",
                "stock_status": "HEALTHY",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1002",
                "material_name": "SKF Precision Angular Bearing 6208-2Z",
                "plant": "PLT-1000",
                "storage_location": "SL-MRO1",
                "available_qty": 14.0,
                "reserved_qty": 10.0,
                "reorder_point": 30.0,
                "uom": "EA",
                "stock_status": "LOW_STOCK",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1003",
                "material_name": "High-Pressure Compressor Seal Kit Viton",
                "plant": "PLT-1000",
                "storage_location": "SL-MRO1",
                "available_qty": 3.0,
                "reserved_qty": 2.0,
                "reorder_point": 10.0,
                "uom": "SET",
                "stock_status": "CRITICAL_LOW",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1004",
                "material_name": "Synthetic Compressor Lubricant ISO VG 46",
                "plant": "PLT-2000",
                "storage_location": "SL-CHEM",
                "available_qty": 480.0,
                "reserved_qty": 60.0,
                "reorder_point": 150.0,
                "uom": "L",
                "stock_status": "HEALTHY",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1005",
                "material_name": "Siemens SINAMICS Servo Drive 15kW",
                "plant": "PLT-1000",
                "storage_location": "SL-ELEC",
                "available_qty": 6.0,
                "reserved_qty": 2.0,
                "reorder_point": 5.0,
                "uom": "EA",
                "stock_status": "HEALTHY",
                "is_simulated": True,
            },
            {
                "material_id": "MAT-1006",
                "material_name": "316L Stainless Valve Manifold Assembly",
                "plant": "PLT-2000",
                "storage_location": "SL-COMP",
                "available_qty": 18.0,
                "reserved_qty": 12.0,
                "reorder_point": 25.0,
                "uom": "EA",
                "stock_status": "LOW_STOCK",
                "is_simulated": True,
            },
        ]
        if material_id:
            stock = [
                s
                for s in stock
                if material_id.lower() in s["material_id"].lower()
                or material_id.lower() in s["material_name"].lower()
            ]
        if plant:
            stock = [s for s in stock if s["plant"].lower() == plant.lower()]
        if low_stock_only:
            stock = [s for s in stock if s["available_qty"] < s["reorder_point"]]
        return self._paginate(stock, limit, offset)

    async def get_purchase_orders(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        now = datetime.now(UTC)
        pos = [
            {
                "po_number": "PO-45000123",
                "vendor": "SKF Industrial Supply GmbH",
                "material_id": "MAT-1002",
                "quantity": 60,
                "uom": "EA",
                "total_value_usd": 3840.00,
                "status": "PENDING_DELIVERY",
                "expected_delivery": (now + timedelta(days=3)).date().isoformat(),
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "po_number": "PO-45000124",
                "vendor": "Atlas Seal & Fluid Systems",
                "material_id": "MAT-1003",
                "quantity": 20,
                "uom": "SET",
                "total_value_usd": 4300.00,
                "status": "PENDING_APPROVAL",
                "expected_delivery": (now + timedelta(days=5)).date().isoformat(),
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "po_number": "PO-45000125",
                "vendor": "Thyssen Titanium Metals",
                "material_id": "MAT-1001",
                "quantity": 800,
                "uom": "KG",
                "total_value_usd": 38800.00,
                "status": "DELIVERED",
                "expected_delivery": (now - timedelta(days=2)).date().isoformat(),
                "plant": "PLT-1000",
                "is_simulated": True,
            },
            {
                "po_number": "PO-45000126",
                "vendor": "Swagelok Flow Components",
                "material_id": "MAT-1006",
                "quantity": 30,
                "uom": "EA",
                "total_value_usd": 11700.00,
                "status": "PENDING_DELIVERY",
                "expected_delivery": (now + timedelta(days=2)).date().isoformat(),
                "plant": "PLT-2000",
                "is_simulated": True,
            },
        ]
        if status:
            pos = [p for p in pos if p["status"].lower() == status.lower()]
        return self._paginate(pos, limit, offset)

    async def get_goods_receipts(
        self, po_number: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        now = datetime.now(UTC)
        receipts = [
            {
                "gr_number": "GR-50001901",
                "po_number": "PO-45000125",
                "material_id": "MAT-1001",
                "received_qty": 800,
                "uom": "KG",
                "posting_date": (now - timedelta(days=2)).date().isoformat(),
                "plant": "PLT-1000",
                "is_simulated": True,
            }
        ]
        if po_number:
            receipts = [r for r in receipts if r["po_number"] == po_number]
        return self._paginate(receipts, limit, offset)

    async def get_material_movements(
        self, material_id: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        now = datetime.now(UTC)
        movements = [
            {
                "movement_doc": "MM-4900112",
                "material_id": "MAT-1001",
                "movement_type": "261_GOODS_ISSUE_ORDER",
                "quantity": -180.0,
                "uom": "KG",
                "order_ref": "PRD-100041",
                "posting_date": (now - timedelta(days=1)).date().isoformat(),
                "is_simulated": True,
            },
            {
                "movement_doc": "MM-4900113",
                "material_id": "MAT-1002",
                "movement_type": "201_CONSUMPTION_MAINT",
                "quantity": -8.0,
                "uom": "EA",
                "order_ref": "PM-900211",
                "posting_date": (now - timedelta(hours=14)).date().isoformat(),
                "is_simulated": True,
            },
            {
                "movement_doc": "MM-4900114",
                "material_id": "MAT-1003",
                "movement_type": "201_CONSUMPTION_MAINT",
                "quantity": -4.0,
                "uom": "SET",
                "order_ref": "PM-900212",
                "posting_date": (now - timedelta(hours=6)).date().isoformat(),
                "is_simulated": True,
            },
        ]
        if material_id:
            movements = [m for m in movements if m["material_id"] == material_id]
        return self._paginate(movements, limit, offset)

    async def get_production_orders(
        self, status: str | None = None, plant: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        now = datetime.now(UTC)
        orders = [
            {
                "order_id": "PRD-100041",
                "product_name": "Turbine Rotor Housing TX-400",
                "plant": "PLT-1000",
                "work_center": "LINE-A1",
                "planned_qty": 120,
                "actual_qty": 96,
                "scrap_qty": 2,
                "status": "DELAYED",
                "delay_reason": "Compressor EQ-COMP-01 pressure drop and low bearing stock (MAT-1002)",
                "scheduled_start": (now - timedelta(days=2)).date().isoformat(),
                "scheduled_end": (now + timedelta(days=1)).date().isoformat(),
                "is_simulated": True,
            },
            {
                "order_id": "PRD-100042",
                "product_name": "Precision Manifold Block M8",
                "plant": "PLT-1000",
                "work_center": "LINE-B2",
                "planned_qty": 250,
                "actual_qty": 245,
                "scrap_qty": 3,
                "status": "COMPLETED",
                "delay_reason": None,
                "scheduled_start": (now - timedelta(days=4)).date().isoformat(),
                "scheduled_end": (now - timedelta(days=1)).date().isoformat(),
                "is_simulated": True,
            },
            {
                "order_id": "PRD-100043",
                "product_name": "High-Pressure Valve Body V3",
                "plant": "PLT-2000",
                "work_center": "LINE-C1",
                "planned_qty": 180,
                "actual_qty": 135,
                "scrap_qty": 1,
                "status": "IN_PROGRESS",
                "delay_reason": None,
                "scheduled_start": (now - timedelta(days=1)).date().isoformat(),
                "scheduled_end": (now + timedelta(days=2)).date().isoformat(),
                "is_simulated": True,
            },
            {
                "order_id": "PRD-100044",
                "product_name": "CNC Spindle Flange SF-90",
                "plant": "PLT-1000",
                "work_center": "LINE-A1",
                "planned_qty": 90,
                "actual_qty": 48,
                "scrap_qty": 4,
                "status": "DELAYED",
                "delay_reason": "Unplanned CNC spindle calibration hold (EQ-CNC-02)",
                "scheduled_start": (now - timedelta(days=1)).date().isoformat(),
                "scheduled_end": now.date().isoformat(),
                "is_simulated": True,
            },
            {
                "order_id": "PRD-100045",
                "product_name": "Hydraulic Actuator Cylinder HC-12",
                "plant": "PLT-2000",
                "work_center": "LINE-C1",
                "planned_qty": 150,
                "actual_qty": 150,
                "scrap_qty": 0,
                "status": "COMPLETED",
                "delay_reason": None,
                "scheduled_start": (now - timedelta(days=6)).date().isoformat(),
                "scheduled_end": (now - timedelta(days=3)).date().isoformat(),
                "is_simulated": True,
            },
        ]
        if status:
            orders = [o for o in orders if o["status"].lower() == status.lower()]
        if plant:
            orders = [o for o in orders if o["plant"].lower() == plant.lower()]
        return self._paginate(orders, limit, offset)

    async def get_equipment(
        self, status: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        equipment = [
            {
                "equipment_id": "EQ-COMP-01",
                "name": "Atlas Rotary Screw Compressor #1",
                "plant": "PLT-1000",
                "work_center": "LINE-A1",
                "status": "WARNING",
                "health_score": 68,
                "operating_hours": 14820,
                "last_maintenance": "2026-11-10",
                "is_simulated": True,
            },
            {
                "equipment_id": "EQ-CNC-02",
                "name": "DMG Mori 5-Axis CNC Mill #2",
                "plant": "PLT-1000",
                "work_center": "LINE-A1",
                "status": "MAINTENANCE_REQUIRED",
                "health_score": 61,
                "operating_hours": 9340,
                "last_maintenance": "2026-10-28",
                "is_simulated": True,
            },
            {
                "equipment_id": "EQ-PRESS-03",
                "name": "Schuler Hydraulic Stamping Press 400T",
                "plant": "PLT-1000",
                "work_center": "LINE-B2",
                "status": "OPERATIONAL",
                "health_score": 94,
                "operating_hours": 6120,
                "last_maintenance": "2026-12-05",
                "is_simulated": True,
            },
            {
                "equipment_id": "EQ-CONV-04",
                "name": "Automated Assembly Conveyor #4",
                "plant": "PLT-2000",
                "work_center": "LINE-C1",
                "status": "OPERATIONAL",
                "health_score": 91,
                "operating_hours": 11200,
                "last_maintenance": "2026-12-01",
                "is_simulated": True,
            },
            {
                "equipment_id": "EQ-ROBO-05",
                "name": "KUKA Welding Robot Cell #5",
                "plant": "PLT-2000",
                "work_center": "LINE-C1",
                "status": "OPERATIONAL",
                "health_score": 89,
                "operating_hours": 7850,
                "last_maintenance": "2026-11-24",
                "is_simulated": True,
            },
        ]
        if status:
            equipment = [e for e in equipment if e["status"].lower() == status.lower()]
        return self._paginate(equipment, limit, offset)

    async def get_maintenance_notifications(
        self, priority: str | None = None, limit: int = 25, offset: int = 0
    ) -> SAPCollectionResult:
        notifs = [
            {
                "notification_id": "NOTIF-80011",
                "equipment_id": "EQ-COMP-01",
                "priority": "HIGH",
                "symptom": "Discharge air pressure fluctuating below 6.2 bar",
                "reported_at": "2026-12-17T08:15:00Z",
                "status": "OPEN",
                "is_simulated": True,
            },
            {
                "notification_id": "NOTIF-80012",
                "equipment_id": "EQ-CNC-02",
                "priority": "CRITICAL",
                "symptom": "Spindle vibration alarm (>4.5 mm/s) during roughing cycle",
                "reported_at": "2026-12-18T06:40:00Z",
                "status": "IN_PROCESS",
                "is_simulated": True,
            },
        ]
        if priority:
            notifs = [n for n in notifs if n["priority"].lower() == priority.lower()]
        return self._paginate(notifs, limit, offset)

    async def get_maintenance_orders(
        self,
        status: str | None = None,
        equipment_id: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> SAPCollectionResult:
        orders = [
            {
                "order_id": "PM-900211",
                "equipment_id": "EQ-COMP-01",
                "equipment_name": "Atlas Rotary Screw Compressor #1",
                "order_type": "CORRECTIVE",
                "priority": "HIGH",
                "status": "OPEN",
                "description": "Replace compressor shaft Viton seal kit and inspect intake valve",
                "assigned_technician": "M. Kowalski",
                "created_date": "2026-12-17",
                "repeat_issue_count": 3,
                "is_simulated": True,
            },
            {
                "order_id": "PM-900212",
                "equipment_id": "EQ-CNC-02",
                "equipment_name": "DMG Mori 5-Axis CNC Mill #2",
                "order_type": "CORRECTIVE",
                "priority": "CRITICAL",
                "status": "IN_PROGRESS",
                "description": "Inspect spindle angular bearings (MAT-1002) and re-run laser alignment",
                "assigned_technician": "R. Patel",
                "created_date": "2026-12-18",
                "repeat_issue_count": 2,
                "is_simulated": True,
            },
            {
                "order_id": "PM-900213",
                "equipment_id": "EQ-PRESS-03",
                "equipment_name": "Schuler Hydraulic Stamping Press 400T",
                "order_type": "PREVENTIVE",
                "priority": "MEDIUM",
                "status": "COMPLETED",
                "description": "Quarterly hydraulic oil filtration and pressure relief test",
                "assigned_technician": "S. Alvarez",
                "created_date": "2026-12-05",
                "repeat_issue_count": 0,
                "is_simulated": True,
            },
            {
                "order_id": "PM-900214",
                "equipment_id": "EQ-COMP-01",
                "equipment_name": "Atlas Rotary Screw Compressor #1",
                "order_type": "CORRECTIVE",
                "priority": "HIGH",
                "status": "COMPLETED",
                "description": "Previous seal & separator filter replacement",
                "assigned_technician": "M. Kowalski",
                "created_date": "2026-11-10",
                "repeat_issue_count": 3,
                "is_simulated": True,
            },
        ]
        if status:
            orders = [o for o in orders if o["status"].lower() == status.lower()]
        if equipment_id:
            orders = [o for o in orders if o["equipment_id"].lower() == equipment_id.lower()]
        return self._paginate(orders, limit, offset)
