import csv
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.sap.service import SAPService
from app.models.document import Document
from app.models.operations import Report


class ReportGenerationService:
    """Generates PDF, Excel (XLSX), and CSV operational reports with full provenance metadata."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()
        self.settings.ensure_directories()

    async def _gather_dataset(
        self, report_type: str, user_id: str, filters: dict[str, Any]
    ) -> tuple[str, list[str], list[list[Any]], str, list[str]]:
        sap = SAPService(self.db, user_id)
        if report_type == "daily_production":
            res = await sap.get_production_orders(plant=filters.get("plant"), limit=100)
            headers = [
                "Order ID",
                "Product",
                "Plant",
                "Line",
                "Planned",
                "Actual",
                "Scrap",
                "Status",
                "Delay Reason",
            ]
            rows = [
                [
                    r["order_id"],
                    r["product_name"],
                    r["plant"],
                    r["work_center"],
                    r["planned_qty"],
                    r["actual_qty"],
                    r["scrap_qty"],
                    r["status"],
                    r.get("delay_reason") or "-",
                ]
                for r in res.items
            ]
            return "Daily Production Report", headers, rows, res.data_source, ["SAP PP Production Orders"]

        if report_type == "inventory_summary":
            res = await sap.get_inventory(
                plant=filters.get("plant"),
                low_stock_only=bool(filters.get("low_stock_only", False)),
                limit=100,
            )
            headers = [
                "Material ID",
                "Name",
                "Plant",
                "Storage Loc",
                "Available",
                "Reserved",
                "Reorder Pt",
                "UoM",
                "Status",
            ]
            rows = [
                [
                    r["material_id"],
                    r["material_name"],
                    r["plant"],
                    r["storage_location"],
                    r["available_qty"],
                    r["reserved_qty"],
                    r["reorder_point"],
                    r["uom"],
                    r["stock_status"],
                ]
                for r in res.items
            ]
            return (
                "Inventory & Stock Health Report",
                headers,
                rows,
                res.data_source,
                ["SAP MM Stock Inventory"],
            )

        if report_type == "maintenance_summary":
            res = await sap.get_maintenance_orders(
                status=filters.get("status"), equipment_id=filters.get("equipment_id"), limit=100
            )
            headers = [
                "PM Order",
                "Equipment ID",
                "Equipment Name",
                "Type",
                "Priority",
                "Status",
                "Technician",
                "Description",
            ]
            rows = [
                [
                    r["order_id"],
                    r["equipment_id"],
                    r["equipment_name"],
                    r["order_type"],
                    r["priority"],
                    r["status"],
                    r["assigned_technician"],
                    r["description"],
                ]
                for r in res.items
            ]
            return (
                "Maintenance Operations Report",
                headers,
                rows,
                res.data_source,
                ["SAP PM Maintenance Orders"],
            )

        if report_type == "purchase_orders":
            res = await sap.get_purchase_orders(status=filters.get("status"), limit=100)
            headers = [
                "PO Number",
                "Vendor",
                "Material ID",
                "Quantity",
                "UoM",
                "Total USD",
                "Status",
                "Expected Delivery",
            ]
            rows = [
                [
                    r["po_number"],
                    r["vendor"],
                    r["material_id"],
                    r["quantity"],
                    r["uom"],
                    r["total_value_usd"],
                    r["status"],
                    r["expected_delivery"],
                ]
                for r in res.items
            ]
            return "Purchase Orders Summary", headers, rows, res.data_source, ["SAP MM Purchase Orders"]

        # operational_ai
        prod = await sap.get_production_orders(limit=50)
        inv = await sap.get_inventory(low_stock_only=True, limit=50)
        pm = await sap.get_maintenance_orders(limit=50)
        docs = (await self.db.execute(select(Document))).scalars().all()
        headers = ["Domain", "Metric", "Value", "Detail"]
        rows = [
            [
                "Production (SAP PP)",
                "Total Orders",
                prod.total,
                f"Delayed: {sum(1 for o in prod.items if o['status'] == 'DELAYED')}",
            ],
            [
                "Inventory (SAP MM)",
                "Low-Stock Materials",
                inv.total,
                ", ".join(i["material_id"] for i in inv.items) or "None",
            ],
            [
                "Maintenance (SAP PM)",
                "Open PM Orders",
                sum(1 for m in pm.items if m["status"] in {"OPEN", "IN_PROGRESS"}),
                f"Total PM Orders: {pm.total}",
            ],
            [
                "Knowledge Base (RAG)",
                "Indexed Documents",
                len(docs),
                f"Total Vector Chunks: {sum(d.chunk_count for d in docs)}",
            ],
        ]
        return (
            "AI Operational Intelligence Summary",
            headers,
            rows,
            f"hybrid:{prod.data_source}+chromadb",
            ["SAP PP", "SAP MM", "SAP PM", "Enterprise Knowledge Base"],
        )

    async def generate_report(
        self,
        *,
        user_id: str,
        report_type: str,
        export_format: str,
        title: str | None = None,
        filters: dict[str, Any] | None = None,
    ) -> Report:
        filters = filters or {}
        default_title, headers, rows, data_source, refs = await self._gather_dataset(
            report_type, user_id, filters
        )
        final_title = title or default_title
        report_id = str(uuid.uuid4())
        generated_at = datetime.now(UTC).isoformat()
        file_path = Path(self.settings.reports_dir) / f"{report_id}.{export_format}"

        if export_format == "csv":
            with file_path.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                writer.writerow(["# Title", final_title])
                writer.writerow(["# Generated At (UTC)", generated_at])
                writer.writerow(["# Data Source", data_source])
                writer.writerow(["# References", "; ".join(refs)])
                writer.writerow([])
                writer.writerow(headers)
                writer.writerows(rows)
        elif export_format == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Report"
            ws.append(["Report Title", final_title])
            ws.append(["Generated At (UTC)", generated_at])
            ws.append(["Data Source", data_source])
            ws.append(["Source References", ", ".join(refs)])
            ws.append(["Filters", str(filters)])
            ws.append([])
            ws.append(headers)
            for r in rows:
                ws.append(r)
            wb.save(str(file_path))
        elif export_format == "pdf":
            doc = SimpleDocTemplate(str(file_path), pagesize=letter)
            styles = getSampleStyleSheet()
            story = [
                Paragraph(f"<b>{final_title}</b>", styles["Title"]),
                Spacer(1, 8),
                Paragraph(
                    f"Generated At (UTC): {generated_at}<br/>Data Source: {data_source}<br/>References: {', '.join(refs)}",
                    styles["Normal"],
                ),
                Spacer(1, 14),
            ]
            table_data = [headers] + [[str(c)[:40] for c in r] for r in rows]
            tbl = Table(table_data, repeatRows=1)
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                    ]
                )
            )
            story.append(tbl)
            doc.build(story)

        report = Report(
            id=report_id,
            title=final_title,
            report_type=report_type,
            export_format=export_format,
            filters=filters,
            data_source=data_source,
            file_path=str(file_path),
            file_size=file_path.stat().st_size,
            status="completed",
            source_references=refs,
            generated_by_id=user_id,
        )
        self.db.add(report)
        await self.db.flush()
        return report
