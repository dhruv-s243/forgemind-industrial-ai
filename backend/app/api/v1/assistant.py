import json
import time

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.agents.graph import IndustrialAgentOrchestrator
from app.ai.rag.service import RAGService
from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.models.chat import AgentExecution, ChatMessage, ChatSession
from app.schemas.assistant import (
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    ChatSessionDetailResponse,
    ChatSessionResponse,
    Citation,
)
from app.schemas.common import MessageResponse
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/assistant", tags=["AI Assistant & RAG"])


@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(
    payload: ChatRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.RAG_QUERY)),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    started = time.perf_counter()

    # Load or create conversation session
    if payload.session_id:
        session = (
            await db.execute(
                select(ChatSession).where(
                    ChatSession.id == payload.session_id, ChatSession.user_id == auth.user.id
                )
            )
        ).scalar_one_or_none()
        if not session:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    else:
        session = ChatSession(
            user_id=auth.user.id,
            title=payload.query[:80],
            context_filters={"doc_category": payload.doc_category} if payload.doc_category else {},
        )
        db.add(session)
        await db.flush()

    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.query,
    )
    db.add(user_msg)
    await db.flush()

    execution_id: str | None = None
    if payload.use_agents:
        orchestrator = IndustrialAgentOrchestrator(db)
        result = await orchestrator.run(
            query=payload.query,
            user_id=auth.user.id,
            user_role=auth.role,
            user_permissions=auth.permissions,
        )
        citations = result.get("citations", [])
        answer = result.get("final_answer", "")
        agent_used = result.get("supervisor_route", "document_research")
        data_sources = result.get("data_sources", [])
        grounded = bool(result.get("grounded", False))
        exec_record = AgentExecution(
            user_id=auth.user.id,
            session_id=session.id,
            query=payload.query,
            supervisor_route=agent_used,
            agents_invoked=result.get("agents_invoked", []),
            tool_calls=result.get("tool_calls", []),
            trace_steps=result.get("trace_steps", []),
            status="awaiting_approval" if result.get("requires_approval") else "completed",
            requires_approval=bool(result.get("requires_approval", False)),
            approval_status=result.get("approval_status"),
            final_answer=answer,
            error_message=result.get("error"),
            duration_ms=int(result.get("duration_ms", 0)),
        )
        db.add(exec_record)
        await db.flush()
        execution_id = exec_record.id
    else:
        rag_res = await RAGService().answer_question(
            query=payload.query,
            user_role=auth.role,
            top_k=payload.top_k,
            doc_category=payload.doc_category,
        )
        citations = rag_res["citations"]
        answer = rag_res["answer"]
        agent_used = "rag_direct"
        data_sources = ["chromadb_rag"] if citations else []
        grounded = rag_res["grounded"]

    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    assistant_msg = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=answer,
        citations=[c.model_dump() for c in citations],
        agent_used=agent_used,
        data_sources=data_sources,
        execution_id=execution_id,
        grounded=grounded,
        latency_ms=latency_ms,
    )
    db.add(assistant_msg)
    await record_audit_log(
        db,
        action="assistant.chat",
        resource_type="chat_session",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=session.id,
        details={"agent_used": agent_used, "citations_count": len(citations), "grounded": grounded},
    )
    await db.commit()
    await db.refresh(assistant_msg)

    return ChatResponse(
        session_id=session.id,
        message=ChatMessageResponse(
            id=assistant_msg.id,
            session_id=assistant_msg.session_id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            citations=[Citation(**c) for c in assistant_msg.citations],
            agent_used=assistant_msg.agent_used,
            data_sources=assistant_msg.data_sources,
            execution_id=assistant_msg.execution_id,
            grounded=assistant_msg.grounded,
            latency_ms=assistant_msg.latency_ms,
            created_at=assistant_msg.created_at,
        ),
        citations=citations,
        agent_used=agent_used,
        data_sources=data_sources,
        execution_id=execution_id,
        grounded=grounded,
        latency_ms=latency_ms,
    )


@router.post("/chat/stream")
async def stream_chat_with_assistant(
    payload: ChatRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.RAG_QUERY)),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """SSE endpoint streaming assistant metadata + answer tokens."""
    response = await chat_with_assistant(payload, auth=auth, db=db)

    async def event_stream():
        meta = {
            "type": "metadata",
            "session_id": response.session_id,
            "agent_used": response.agent_used,
            "data_sources": response.data_sources,
            "citations": [c.model_dump() for c in response.citations],
            "grounded": response.grounded,
            "execution_id": response.execution_id,
        }
        yield f"data: {json.dumps(meta)}\n\n"
        words = response.message.content.split(" ")
        chunk_buf: list[str] = []
        for word in words:
            chunk_buf.append(word)
            if len(chunk_buf) >= 6:
                yield f"data: {json.dumps({'type': 'token', 'text': ' '.join(chunk_buf) + ' '})}\n\n"
                chunk_buf.clear()
        if chunk_buf:
            yield f"data: {json.dumps({'type': 'token', 'text': ' '.join(chunk_buf)})}\n\n"
        yield f"data: {json.dumps({'type': 'done', 'latency_ms': response.latency_ms})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ChatSessionResponse])
async def list_conversations(
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.RAG_QUERY)),
    db: AsyncSession = Depends(get_db),
) -> list[ChatSessionResponse]:
    rows = (
        (
            await db.execute(
                select(ChatSession)
                .where(ChatSession.user_id == auth.user.id)
                .order_by(ChatSession.updated_at.desc())
                .limit(50)
            )
        )
        .scalars()
        .all()
    )
    return [ChatSessionResponse.model_validate(r) for r in rows]


@router.get("/conversations/{session_id}", response_model=ChatSessionDetailResponse)
async def get_conversation(
    session_id: str,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.RAG_QUERY)),
    db: AsyncSession = Depends(get_db),
) -> ChatSessionDetailResponse:
    session = (
        await db.execute(
            select(ChatSession)
            .options(selectinload(ChatSession.messages))
            .where(ChatSession.id == session_id, ChatSession.user_id == auth.user.id)
        )
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return ChatSessionDetailResponse.model_validate(session)


@router.delete("/conversations/{session_id}", response_model=MessageResponse)
async def delete_conversation(
    session_id: str,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.RAG_QUERY)),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    session = (
        await db.execute(
            select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == auth.user.id)
        )
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    await db.delete(session)
    await db.commit()
    return MessageResponse(message="Conversation deleted.")
