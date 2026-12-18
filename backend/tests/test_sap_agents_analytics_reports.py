import pytest
from httpx import AsyncClient

from app.integrations.sap.base import SAPConnectionError
from app.integrations.sap.odata_adapter import RealSAPODataAdapter


@pytest.mark.asyncio
async def test_mock_sap_endpoints_and_odata_error_handling(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    health = await client.get("/sap/health", headers=admin_headers)
    assert health.status_code == 200
    assert health.json()["is_simulated"] is True
    assert health.json()["data_source"] == "simulated"

    for path in (
        "/sap/materials",
        "/sap/inventory?low_stock_only=true",
        "/sap/purchase-orders",
        "/sap/production-orders",
        "/sap/maintenance-orders",
        "/sap/equipment",
    ):
        resp = await client.get(path, headers=admin_headers)
        assert resp.status_code == 200, path
        data = resp.json()
        assert data["is_simulated"] is True
        assert data["data_source"] == "simulated"
        assert len(data["items"]) >= 1

    # Verify RealSAPODataAdapter fails cleanly without credentials
    odata = RealSAPODataAdapter(
        base_url="https://sap.example.invalid",
        sap_client="100",
        auth_type="basic",
        timeout_seconds=2,
        max_retries=0,
        mm_service_path="/sap/mm",
        pp_service_path="/sap/pp",
        pm_service_path="/sap/pm",
    )
    with pytest.raises(SAPConnectionError):
        await odata.get_materials()


@pytest.mark.asyncio
async def test_langgraph_agent_routing_approval_analytics_and_reports(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    # 1. Production delay -> routes to production_analysis + document_research
    prod_run = await client.post(
        "/agents/run",
        headers=admin_headers,
        json={"query": "Why is production delayed?"},
    )
    assert prod_run.status_code == 200, prod_run.text
    p_data = prod_run.json()
    assert "production_analysis" in p_data["agents_invoked"]
    assert "PRD-100041" in (p_data["final_answer"] or "")

    # 2. Inventory stock query -> inventory_intelligence
    inv_run = await client.post(
        "/agents/run",
        headers=admin_headers,
        json={"query": "What is the current stock of material MAT-1002 and pending purchase orders?"},
    )
    assert inv_run.status_code == 200
    assert "inventory_intelligence" in inv_run.json()["agents_invoked"]

    # 3. Maintenance query -> maintenance_assistant
    maint_run = await client.post(
        "/agents/run",
        headers=admin_headers,
        json={"query": "Which machines have pending maintenance orders for compressor failure?"},
    )
    assert maint_run.status_code == 200
    assert "maintenance_assistant" in maint_run.json()["agents_invoked"]

    # 4. Report generation agent triggers human approval workflow
    rep_run = await client.post(
        "/agents/run",
        headers=admin_headers,
        json={"query": "Generate an executive report summary", "require_approval_for_sensitive": True},
    )
    assert rep_run.status_code == 200
    exec_id = rep_run.json()["id"]
    assert rep_run.json()["requires_approval"] is True
    assert rep_run.json()["status"] == "awaiting_approval"

    approved = await client.post(
        f"/agents/executions/{exec_id}/approve",
        headers=admin_headers,
        json={"approved": True, "comment": "Approved for shift handover"},
    )
    assert approved.status_code == 200
    assert approved.json()["approval_status"] == "approved"

    # 5. Analytics endpoints
    for ep in (
        "/analytics/overview",
        "/analytics/production?period=daily",
        "/analytics/production?period=weekly",
        "/analytics/inventory",
        "/analytics/maintenance",
        "/analytics/ai",
    ):
        r = await client.get(ep, headers=admin_headers)
        assert r.status_code == 200, ep

    # 6. Generate & Download PDF, XLSX, CSV Reports
    for fmt in ("pdf", "xlsx", "csv"):
        gen = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"report_type": "daily_production", "export_format": fmt},
        )
        assert gen.status_code == 201, gen.text
        rep_id = gen.json()["id"]
        dl = await client.get(f"/reports/{rep_id}/download", headers=admin_headers)
        assert dl.status_code == 200
        assert len(dl.content) > 50

    # 7. Notifications alert evaluation & Audit logs
    alerts = await client.post("/notifications/check-alerts", headers=admin_headers)
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1

    logs = await client.get("/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert logs.json()["total"] >= 1
