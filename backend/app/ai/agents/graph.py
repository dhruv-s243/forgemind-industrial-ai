import time
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm.provider import get_llm_provider
from app.ai.rag.service import RAGService
from app.core.permissions import PermissionCode
from app.core.security import detect_prompt_injection
from app.integrations.sap.service import SAPService
from app.schemas.assistant import AgentInfoResponse, Citation

AGENT_CATALOG: list[AgentInfoResponse] = [
    AgentInfoResponse(
        name="document_research",
        display_name="Document Research Agent",
        description="Retrieves and verifies SOPs, manuals, and compliance records from ChromaDB RAG.",
        capabilities=["semantic_search", "citation_verification", "role_filtered_retrieval"],
        data_sources=["chromadb_rag"],
    ),
    AgentInfoResponse(
        name="inventory_intelligence",
        display_name="Inventory Intelligence Agent",
        description="Analyzes SAP MM stock levels, low-stock materials, and pending purchase orders.",
        capabilities=["stock_lookup", "low_stock_detection", "po_tracking"],
        data_sources=["sap_mm"],
    ),
    AgentInfoResponse(
        name="production_analysis",
        display_name="Production Analysis Agent",
        description="Monitors SAP PP production orders, throughput achievement, and delay root causes.",
        capabilities=["production_order_analysis", "delay_diagnostics", "output_comparison"],
        data_sources=["sap_pp"],
    ),
    AgentInfoResponse(
        name="maintenance_assistant",
        display_name="Maintenance Assistant Agent",
        description="Correlates SAP PM equipment health, open maintenance orders, and repair procedures.",
        capabilities=["equipment_diagnostics", "pm_order_lookup", "procedure_correlation"],
        data_sources=["sap_pm", "chromadb_rag"],
    ),
    AgentInfoResponse(
        name="report_generation",
        display_name="Report Generation Agent",
        description="Compiles structured cross-domain operational summaries with approval controls.",
        capabilities=["operational_summary", "approval_gated_actions"],
        data_sources=["sap_mm", "sap_pp", "sap_pm", "chromadb_rag"],
    ),
]


class AgentState(TypedDict, total=False):
    query: str
    user_id: str
    user_role: str
    user_permissions: set[str]
    target_agent: str | None
    require_approval_for_sensitive: bool
    supervisor_route: str
    selected_agents: list[str]
    agents_invoked: list[str]
    tool_calls: list[dict[str, Any]]
    trace_steps: list[dict[str, Any]]
    citations: list[Citation]
    data_sources: list[str]
    evidence_blocks: list[str]
    requires_approval: bool
    approval_status: str | None
    final_answer: str
    grounded: bool
    error: str | None


def route_query(query: str, target_agent: str | None = None) -> tuple[str, list[str]]:
    """Determine intent and specialized agents to invoke."""
    if target_agent and target_agent != "auto":
        return f"direct:{target_agent}", [target_agent]

    q = query.lower()
    selected: list[str] = []

    if any(k in q for k in ["delay", "production", "output", "shift", "line", "oee", "planned", "compare"]):
        selected.append("production_analysis")
    if any(k in q for k in ["stock", "inventory", "material", "purchase order", "po-", "reorder", "mat-"]):
        selected.append("inventory_intelligence")
    if any(
        k in q
        for k in ["maintenance", "compressor", "cnc", "machine", "equipment", "failure", "repair", "pm-"]
    ):
        selected.append("maintenance_assistant")
    if any(k in q for k in ["report", "export", "summary brief", "executive report"]):
        selected.append("report_generation")
    if any(k in q for k in ["sop", "procedure", "manual", "policy", "document", "why", "guideline"]):
        if "document_research" not in selected:
            selected.append("document_research")

    if not selected:
        selected = ["document_research"]

    route_label = "+".join(selected)
    return route_label, selected


class IndustrialAgentOrchestrator:
    """LangGraph-powered Supervisor & Multi-Agent Orchestrator with RBAC enforcement."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.sap_service = SAPService(db)
        self.rag_service = RAGService()

    async def run(
        self,
        *,
        query: str,
        user_id: str,
        user_role: str,
        user_permissions: set[str],
        target_agent: str | None = None,
        require_approval_for_sensitive: bool = True,
    ) -> AgentState:
        start = time.perf_counter()

        if detect_prompt_injection(query):
            return {
                "query": query,
                "supervisor_route": "security_blocked",
                "agents_invoked": [],
                "tool_calls": [],
                "trace_steps": [
                    {
                        "step": "security_gate",
                        "status": "blocked",
                        "detail": "Prompt injection attempt neutralized before agent execution.",
                    }
                ],
                "citations": [],
                "data_sources": [],
                "requires_approval": False,
                "approval_status": None,
                "final_answer": "Request blocked by AI security policy: instruction-override patterns are not permitted.",
                "grounded": False,
                "error": "prompt_injection_detected",
            }

        async def supervisor_node(state: AgentState) -> AgentState:
            route_label, selected = route_query(state["query"], state.get("target_agent"))
            traces = list(state.get("trace_steps", []))
            traces.append(
                {
                    "step": "supervisor",
                    "status": "routed",
                    "detail": f"Supervisor routed query to: {', '.join(selected)}",
                }
            )
            return {
                "supervisor_route": route_label,
                "selected_agents": selected,
                "trace_steps": traces,
            }

        async def workers_node(state: AgentState) -> AgentState:
            selected = state.get("selected_agents", ["document_research"])
            invoked: list[str] = []
            tools: list[dict[str, Any]] = list(state.get("tool_calls", []))
            traces: list[dict[str, Any]] = list(state.get("trace_steps", []))
            citations: list[Citation] = list(state.get("citations", []))
            sources: list[str] = list(state.get("data_sources", []))
            evidence: list[str] = list(state.get("evidence_blocks", []))
            perms = state.get("user_permissions", set())
            requires_approval = False
            approval_status: str | None = None

            for agent_name in selected:
                if agent_name == "document_research":
                    if PermissionCode.RAG_QUERY.value not in perms:
                        traces.append(
                            {"step": agent_name, "status": "denied", "detail": "Missing rag:query permission"}
                        )
                        continue
                    invoked.append(agent_name)
                    found = self.rag_service.retrieve(
                        query=state["query"],
                        user_role=state["user_role"],
                    )
                    tools.append({"agent": agent_name, "tool": "chromadb.retrieve", "hits": len(found)})
                    if found:
                        citations.extend(found)
                        sources.append("chromadb_rag")
                        for c in found:
                            evidence.append(
                                f"[DOC {c.filename} p.{c.page_number} score={c.score}] {c.excerpt}"
                            )
                    traces.append(
                        {
                            "step": agent_name,
                            "status": "completed",
                            "detail": f"Retrieved {len(found)} citations",
                        }
                    )

                elif agent_name == "inventory_intelligence":
                    if PermissionCode.SAP_READ.value not in perms:
                        traces.append(
                            {"step": agent_name, "status": "denied", "detail": "Missing sap:read permission"}
                        )
                        continue
                    invoked.append(agent_name)
                    inv = await self.sap_service.get_inventory(limit=25)
                    pos = await self.sap_service.get_purchase_orders(limit=25)
                    tools.append(
                        {
                            "agent": agent_name,
                            "tool": "sap.mm.inventory",
                            "count": inv.total,
                            "simulated": inv.is_simulated,
                        }
                    )
                    tools.append(
                        {
                            "agent": agent_name,
                            "tool": "sap.mm.purchase_orders",
                            "count": pos.total,
                            "simulated": pos.is_simulated,
                        }
                    )
                    sources.append(f"sap_mm ({inv.data_source})")
                    low_stock = [
                        i for i in inv.items if i.get("available_qty", 0) < i.get("reorder_point", 0)
                    ]
                    pending_pos = [p for p in pos.items if "PENDING" in str(p.get("status", "")).upper()]
                    for item in inv.items:
                        evidence.append(
                            f"[SAP MM Stock | {item['material_id']} {item['material_name']}] "
                            f"Available: {item['available_qty']} {item['uom']} (Reorder Point: {item['reorder_point']}, Status: {item['stock_status']}, DataSource: {inv.data_source})"
                        )
                    for po in pending_pos:
                        evidence.append(
                            f"[SAP MM PO | {po['po_number']}] Vendor: {po['vendor']}, Material: {po['material_id']}, Qty: {po['quantity']} {po['uom']}, Status: {po['status']}, ETA: {po['expected_delivery']}"
                        )
                    traces.append(
                        {
                            "step": agent_name,
                            "status": "completed",
                            "detail": f"Inspected {len(inv.items)} stock items ({len(low_stock)} low-stock) and {len(pending_pos)} pending POs",
                        }
                    )

                elif agent_name == "production_analysis":
                    if PermissionCode.SAP_READ.value not in perms:
                        traces.append(
                            {"step": agent_name, "status": "denied", "detail": "Missing sap:read permission"}
                        )
                        continue
                    invoked.append(agent_name)
                    orders = await self.sap_service.get_production_orders(limit=25)
                    tools.append(
                        {
                            "agent": agent_name,
                            "tool": "sap.pp.production_orders",
                            "count": orders.total,
                            "simulated": orders.is_simulated,
                        }
                    )
                    sources.append(f"sap_pp ({orders.data_source})")
                    delayed = [o for o in orders.items if o.get("status") == "DELAYED"]
                    planned = sum(o.get("planned_qty", 0) for o in orders.items)
                    actual = sum(o.get("actual_qty", 0) for o in orders.items)
                    pct = round((actual / planned) * 100, 1) if planned else 0.0
                    evidence.append(
                        f"[SAP PP Overview | DataSource: {orders.data_source}] Total orders: {len(orders.items)}, Delayed: {len(delayed)}, Planned Qty: {planned}, Actual Qty: {actual} ({pct}% achievement)."
                    )
                    for o in orders.items:
                        reason = f" | Delay Reason: {o['delay_reason']}" if o.get("delay_reason") else ""
                        evidence.append(
                            f"[SAP PP Order {o['order_id']} | {o['work_center']}] {o['product_name']} - Status: {o['status']}, Actual/Planned: {o['actual_qty']}/{o['planned_qty']}{reason}"
                        )
                    traces.append(
                        {
                            "step": agent_name,
                            "status": "completed",
                            "detail": f"Analyzed {len(orders.items)} production orders ({len(delayed)} delayed)",
                        }
                    )

                elif agent_name == "maintenance_assistant":
                    if PermissionCode.SAP_READ.value not in perms:
                        traces.append(
                            {"step": agent_name, "status": "denied", "detail": "Missing sap:read permission"}
                        )
                        continue
                    invoked.append(agent_name)
                    eq = await self.sap_service.get_equipment(limit=25)
                    pm = await self.sap_service.get_maintenance_orders(limit=25)
                    tools.append(
                        {
                            "agent": agent_name,
                            "tool": "sap.pm.equipment",
                            "count": eq.total,
                            "simulated": eq.is_simulated,
                        }
                    )
                    tools.append(
                        {
                            "agent": agent_name,
                            "tool": "sap.pm.maintenance_orders",
                            "count": pm.total,
                            "simulated": pm.is_simulated,
                        }
                    )
                    sources.append(f"sap_pm ({pm.data_source})")
                    for machine in eq.items:
                        evidence.append(
                            f"[SAP PM Equipment {machine['equipment_id']}] {machine['name']} | Status: {machine['status']} | Health Score: {machine['health_score']}/100"
                        )
                    for order in pm.items:
                        evidence.append(
                            f"[SAP PM Order {order['order_id']} | {order['equipment_id']}] Priority: {order['priority']}, Status: {order['status']} - {order['description']} (Repeat Count: {order.get('repeat_issue_count', 0)})"
                        )
                    # Also check RAG for maintenance SOPs
                    if PermissionCode.RAG_QUERY.value in perms:
                        maint_docs = self.rag_service.retrieve(
                            query=state["query"], user_role=state["user_role"]
                        )
                        if maint_docs:
                            citations.extend(maint_docs)
                            sources.append("chromadb_rag")
                            for c in maint_docs:
                                evidence.append(f"[DOC {c.filename} p.{c.page_number}] {c.excerpt}")
                    traces.append(
                        {
                            "step": agent_name,
                            "status": "completed",
                            "detail": f"Checked {len(eq.items)} machines & {len(pm.items)} maintenance orders",
                        }
                    )

                elif agent_name == "report_generation":
                    if PermissionCode.REPORTS_GENERATE.value not in perms:
                        traces.append(
                            {
                                "step": agent_name,
                                "status": "denied",
                                "detail": "Missing reports:generate permission",
                            }
                        )
                        continue
                    invoked.append(agent_name)
                    if state.get("require_approval_for_sensitive", True):
                        requires_approval = True
                        approval_status = "pending_approval"
                    prod = await self.sap_service.get_production_orders(limit=25)
                    inv = await self.sap_service.get_inventory(low_stock_only=True, limit=25)
                    pm = await self.sap_service.get_maintenance_orders(limit=25)
                    sources.append(f"sap_reporting ({prod.data_source})")
                    evidence.append(
                        f"[Operational Report Snapshot | DataSource: {prod.data_source}] Production Orders: {prod.total}, Low-Stock Alerts: {inv.total}, Maintenance Orders: {pm.total}."
                    )
                    traces.append(
                        {
                            "step": agent_name,
                            "status": "awaiting_approval" if requires_approval else "completed",
                            "detail": "Prepared cross-domain operational summary; human approval flagged for export dispatch."
                            if requires_approval
                            else "Prepared cross-domain operational summary.",
                        }
                    )

            return {
                "agents_invoked": invoked,
                "tool_calls": tools,
                "trace_steps": traces,
                "citations": citations,
                "data_sources": sorted(set(sources)),
                "evidence_blocks": evidence,
                "requires_approval": requires_approval,
                "approval_status": approval_status,
            }

        async def synthesizer_node(state: AgentState) -> AgentState:
            evidence = state.get("evidence_blocks", [])
            traces = list(state.get("trace_steps", []))
            if not evidence:
                traces.append(
                    {"step": "synthesizer", "status": "no_evidence", "detail": "No authorized data matched"}
                )
                return {
                    "final_answer": (
                        "Information unavailable: no authorized enterprise documents or SAP records "
                        "matched your request."
                    ),
                    "grounded": False,
                    "trace_steps": traces,
                }

            system_prompt = (
                "You are the Enterprise Industrial AI Supervisor Synthesizer. "
                "Combine the verified SAP operational records and retrieved document excerpts below. "
                "Clearly indicate whether SAP data is simulated or live OData, cite exact document filenames/pages, "
                "never fabricate facts, and provide actionable operational recommendations."
            )
            user_prompt = (
                "=== VERIFIED ENTERPRISE CONTEXT ===\n"
                + "\n".join(evidence)
                + f"\n\n=== USER QUESTION ===\n{state['query']}"
            )
            llm = get_llm_provider()
            answer = await llm.generate(system_prompt, user_prompt)
            if state.get("requires_approval"):
                answer += (
                    "\n\n> **Approval Required**: This workflow includes an automated report/action dispatch "
                    "awaiting Manager/Admin approval in the AI Agents console."
                )
            traces.append(
                {"step": "synthesizer", "status": "completed", "detail": "Synthesized grounded response"}
            )
            return {
                "final_answer": answer,
                "grounded": True,
                "trace_steps": traces,
            }

        graph = StateGraph(AgentState)
        graph.add_node("supervisor", supervisor_node)
        graph.add_node("workers", workers_node)
        graph.add_node("synthesizer", synthesizer_node)
        graph.add_edge(START, "supervisor")
        graph.add_edge("supervisor", "workers")
        graph.add_edge("workers", "synthesizer")
        graph.add_edge("synthesizer", END)

        compiled = graph.compile()
        initial_state: AgentState = {
            "query": query,
            "user_id": user_id,
            "user_role": user_role,
            "user_permissions": user_permissions,
            "target_agent": target_agent,
            "require_approval_for_sensitive": require_approval_for_sensitive,
            "tool_calls": [],
            "trace_steps": [],
            "citations": [],
            "data_sources": [],
            "evidence_blocks": [],
        }
        result = await compiled.ainvoke(initial_state)
        result["duration_ms"] = int((time.perf_counter() - start) * 1000)
        return result
