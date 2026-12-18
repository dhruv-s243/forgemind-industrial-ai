import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agents.graph import AGENT_CATALOG, IndustrialAgentOrchestrator
from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.models.chat import AgentExecution
from app.schemas.assistant import (
    AgentApprovalRequest,
    AgentExecutionResponse,
    AgentInfoResponse,
    AgentRunRequest,
)
from app.schemas.common import PaginatedResponse
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/agents", tags=["AI Agents (LangGraph)"])


@router.get("", response_model=list[AgentInfoResponse])
async def list_agents(
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.AGENTS_RUN)),
) -> list[AgentInfoResponse]:
    return AGENT_CATALOG


@router.post("/run", response_model=AgentExecutionResponse)
async def run_agent_workflow(
    payload: AgentRunRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.AGENTS_RUN)),
    db: AsyncSession = Depends(get_db),
) -> AgentExecutionResponse:
    orchestrator = IndustrialAgentOrchestrator(db)
    result = await orchestrator.run(
        query=payload.query,
        user_id=auth.user.id,
        user_role=auth.role,
        user_permissions=auth.permissions,
        target_agent=payload.target_agent,
        require_approval_for_sensitive=payload.require_approval_for_sensitive,
    )

    exec_row = AgentExecution(
        user_id=auth.user.id,
        session_id=payload.session_id,
        query=payload.query,
        supervisor_route=result.get("supervisor_route", "unknown"),
        agents_invoked=result.get("agents_invoked", []),
        tool_calls=result.get("tool_calls", []),
        trace_steps=result.get("trace_steps", []),
        status="blocked"
        if result.get("error") == "prompt_injection_detected"
        else ("awaiting_approval" if result.get("requires_approval") else "completed"),
        requires_approval=bool(result.get("requires_approval", False)),
        approval_status=result.get("approval_status"),
        final_answer=result.get("final_answer"),
        error_message=result.get("error"),
        duration_ms=int(result.get("duration_ms", 0)),
    )
    db.add(exec_row)
    await record_audit_log(
        db,
        action="agent.run",
        resource_type="agent_execution",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=exec_row.id,
        details={"route": exec_row.supervisor_route, "status": exec_row.status},
    )
    await db.commit()
    await db.refresh(exec_row)
    return AgentExecutionResponse.model_validate(exec_row)


@router.get("/executions", response_model=PaginatedResponse[AgentExecutionResponse])
async def list_agent_executions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.AGENTS_RUN)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AgentExecutionResponse]:
    stmt = select(AgentExecution).order_by(AgentExecution.created_at.desc())
    count_stmt = select(func.count(AgentExecution.id))
    if auth.role not in {"admin", "manager"}:
        stmt = stmt.where(AgentExecution.user_id == auth.user.id)
        count_stmt = count_stmt.where(AgentExecution.user_id == auth.user.id)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return PaginatedResponse(
        items=[AgentExecutionResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/executions/{execution_id}", response_model=AgentExecutionResponse)
async def get_agent_execution(
    execution_id: str,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.AGENTS_RUN)),
    db: AsyncSession = Depends(get_db),
) -> AgentExecutionResponse:
    row = (
        await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution record not found.")
    if auth.role not in {"admin", "manager"} and row.user_id != auth.user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return AgentExecutionResponse.model_validate(row)


@router.post("/executions/{execution_id}/approve", response_model=AgentExecutionResponse)
async def approve_agent_execution(
    execution_id: str,
    payload: AgentApprovalRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.AGENTS_APPROVE)),
    db: AsyncSession = Depends(get_db),
) -> AgentExecutionResponse:
    row = (
        await db.execute(select(AgentExecution).where(AgentExecution.id == execution_id))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution record not found.")

    row.approval_status = "approved" if payload.approved else "rejected"
    row.status = "completed" if payload.approved else "rejected"
    row.approved_by_id = auth.user.id
    row.approval_comment = payload.comment
    await record_audit_log(
        db,
        action="agent.approval",
        resource_type="agent_execution",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=row.id,
        details={"approved": payload.approved, "comment": payload.comment},
    )
    await db.commit()
    await db.refresh(row)
    return AgentExecutionResponse.model_validate(row)
