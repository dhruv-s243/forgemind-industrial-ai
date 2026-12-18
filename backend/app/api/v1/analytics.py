from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.integrations.sap.service import SAPService
from app.models.chat import AgentExecution, ChatMessage
from app.models.document import Document
from app.models.sap import IntegrationLog

router = APIRouter(prefix="/analytics", tags=["Industrial Analytics"])


@router.get("/overview")
async def analytics_overview(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sap = SAPService(db, auth.user.id)
    prod = await sap.get_production_orders(limit=50)
    inv = await sap.get_inventory(limit=50)
    pm = await sap.get_maintenance_orders(limit=50)
    eq = await sap.get_equipment(limit=50)

    planned = sum(o.get("planned_qty", 0) for o in prod.items)
    actual = sum(o.get("actual_qty", 0) for o in prod.items)
    achievement = round((actual / planned) * 100, 1) if planned else 0.0
    low_stock_count = sum(1 for i in inv.items if i.get("available_qty", 0) < i.get("reorder_point", 0))
    open_pm = sum(1 for m in pm.items if m.get("status") in {"OPEN", "IN_PROGRESS"})

    total_docs = (await db.execute(select(func.count(Document.id)))).scalar_one()
    total_ai_queries = (
        await db.execute(select(func.count(ChatMessage.id)).where(ChatMessage.role == "assistant"))
    ).scalar_one()

    return {
        "kpis": {
            "production_achievement_pct": achievement,
            "active_production_orders": len(prod.items),
            "delayed_production_orders": sum(1 for o in prod.items if o.get("status") == "DELAYED"),
            "low_stock_materials": low_stock_count,
            "open_maintenance_orders": open_pm,
            "equipment_count": len(eq.items),
            "indexed_documents": total_docs,
            "total_ai_queries": total_ai_queries,
        },
        "is_simulated": prod.is_simulated,
        "data_source": prod.data_source,
    }


@router.get("/production")
async def production_analytics(
    period: str = Query(default="daily", pattern=r"^(daily|weekly|monthly)$"),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sap = SAPService(db, auth.user.id)
    orders_res = await sap.get_production_orders(limit=50)
    orders = orders_res.items

    total_planned = sum(o.get("planned_qty", 0) for o in orders)
    total_actual = sum(o.get("actual_qty", 0) for o in orders)
    total_scrap = sum(o.get("scrap_qty", 0) for o in orders)
    achievement_pct = round((total_actual / total_planned) * 100, 1) if total_planned else 0.0

    # Group by work center from SAP PP records
    by_line: dict[str, dict[str, int]] = {}
    for o in orders:
        wc = o.get("work_center", "UNKNOWN")
        bucket = by_line.setdefault(wc, {"planned": 0, "actual": 0, "scrap": 0})
        bucket["planned"] += int(o.get("planned_qty", 0))
        bucket["actual"] += int(o.get("actual_qty", 0))
        bucket["scrap"] += int(o.get("scrap_qty", 0))

    if period == "daily":
        trend = [
            {
                "label": o["order_id"],
                "planned": o["planned_qty"],
                "actual": o["actual_qty"],
                "target": o["planned_qty"],
            }
            for o in orders
        ]
    elif period == "weekly":
        trend = [
            {"label": line, "planned": vals["planned"], "actual": vals["actual"], "target": vals["planned"]}
            for line, vals in by_line.items()
        ]
    else:
        trend = [
            {
                "label": "Plant PLT-1000",
                "planned": sum(o["planned_qty"] for o in orders if o["plant"] == "PLT-1000"),
                "actual": sum(o["actual_qty"] for o in orders if o["plant"] == "PLT-1000"),
                "target": 460,
            },
            {
                "label": "Plant PLT-2000",
                "planned": sum(o["planned_qty"] for o in orders if o["plant"] == "PLT-2000"),
                "actual": sum(o["actual_qty"] for o in orders if o["plant"] == "PLT-2000"),
                "target": 330,
            },
        ]

    status_counts = Counter(o.get("status", "UNKNOWN") for o in orders)
    return {
        "period": period,
        "summary": {
            "total_planned": total_planned,
            "total_actual": total_actual,
            "total_scrap": total_scrap,
            "achievement_pct": achievement_pct,
            "status_breakdown": [{"status": k, "count": v} for k, v in status_counts.items()],
        },
        "trends": trend,
        "orders": orders,
        "is_simulated": orders_res.is_simulated,
        "data_source": orders_res.data_source,
    }


@router.get("/inventory")
async def inventory_analytics(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sap = SAPService(db, auth.user.id)
    inv_res = await sap.get_inventory(limit=50)
    po_res = await sap.get_purchase_orders(limit=50)
    adapter_res = await sap._execute_logged(
        "MM", "/sap/movements", lambda a: a.get_material_movements(limit=50)
    )

    low_stock = [i for i in inv_res.items if i.get("available_qty", 0) < i.get("reorder_point", 0)]
    po_status = Counter(p.get("status", "UNKNOWN") for p in po_res.items)

    return {
        "summary": {
            "total_skus": len(inv_res.items),
            "low_stock_count": len(low_stock),
            "pending_po_count": sum(1 for p in po_res.items if "PENDING" in str(p.get("status", ""))),
            "total_po_value_usd": round(sum(float(p.get("total_value_usd", 0)) for p in po_res.items), 2),
        },
        "stock_levels": [
            {
                "material_id": i["material_id"],
                "name": i["material_name"],
                "available": i["available_qty"],
                "reorder_point": i["reorder_point"],
                "status": i["stock_status"],
            }
            for i in inv_res.items
        ],
        "low_stock_items": low_stock,
        "po_status_breakdown": [{"status": k, "count": v} for k, v in po_status.items()],
        "movements": adapter_res.items,
        "is_simulated": inv_res.is_simulated,
        "data_source": inv_res.data_source,
    }


@router.get("/maintenance")
async def maintenance_analytics(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sap = SAPService(db, auth.user.id)
    eq_res = await sap.get_equipment(limit=50)
    pm_res = await sap.get_maintenance_orders(limit=50)

    eq_status = Counter(e.get("status", "UNKNOWN") for e in eq_res.items)
    pm_status = Counter(m.get("status", "UNKNOWN") for m in pm_res.items)
    repeated = [
        {
            "equipment_id": m["equipment_id"],
            "equipment_name": m["equipment_name"],
            "repeat_issue_count": m.get("repeat_issue_count", 0),
            "description": m["description"],
        }
        for m in pm_res.items
        if m.get("repeat_issue_count", 0) >= 2
    ]

    return {
        "summary": {
            "total_equipment": len(eq_res.items),
            "open_orders": sum(1 for m in pm_res.items if m.get("status") in {"OPEN", "IN_PROGRESS"}),
            "avg_health_score": round(
                sum(float(e.get("health_score", 0)) for e in eq_res.items) / max(len(eq_res.items), 1), 1
            ),
            "repeated_issue_alerts": len(repeated),
        },
        "equipment_status_breakdown": [{"status": k, "count": v} for k, v in eq_status.items()],
        "order_status_breakdown": [{"status": k, "count": v} for k, v in pm_status.items()],
        "equipment": eq_res.items,
        "repeated_issues": repeated,
        "is_simulated": pm_res.is_simulated,
        "data_source": pm_res.data_source,
    }


@router.get("/ai")
async def ai_analytics(
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    msgs = (await db.execute(select(ChatMessage).where(ChatMessage.role == "assistant"))).scalars().all()
    execs = (await db.execute(select(AgentExecution))).scalars().all()
    docs = (await db.execute(select(Document))).scalars().all()
    sap_failures = (
        await db.execute(select(func.count(IntegrationLog.id)).where(IntegrationLog.success.is_(False)))
    ).scalar_one()

    agent_counts: Counter[str] = Counter()
    for ex in execs:
        for ag in ex.agents_invoked or []:
            agent_counts[ag] += 1

    latencies = [m.latency_ms for m in msgs if m.latency_ms is not None]
    avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else 0.0
    failed_queries = sum(1 for m in msgs if not m.grounded) + sum(
        1 for ex in execs if ex.status in {"failed", "blocked"}
    )
    total_citations = sum(len(m.citations or []) for m in msgs)

    return {
        "summary": {
            "total_ai_queries": len(msgs),
            "total_agent_runs": len(execs),
            "total_citations_served": total_citations,
            "failed_or_ungrounded_queries": failed_queries,
            "avg_latency_ms": avg_latency,
            "indexed_documents": len(docs),
            "total_vector_chunks": sum(d.chunk_count for d in docs),
            "sap_integration_failures": sap_failures,
        },
        "most_used_agents": [{"agent": k, "count": v} for k, v in agent_counts.most_common(10)],
        "is_simulated": False,
        "data_source": "platform_telemetry_db",
    }
