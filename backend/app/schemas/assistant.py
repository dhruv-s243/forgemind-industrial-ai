from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    filename: str
    title: str
    chunk_index: int
    page_number: int | None = None
    score: float
    excerpt: str


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None
    doc_category: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    use_agents: bool = True


class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    citations: list[Citation] = []
    agent_used: str | None = None
    data_sources: list[str] = []
    execution_id: str | None = None
    grounded: bool = True
    latency_ms: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    session_id: str
    message: ChatMessageResponse
    citations: list[Citation]
    agent_used: str
    data_sources: list[str]
    execution_id: str | None = None
    grounded: bool
    latency_ms: float


class ChatSessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionDetailResponse(ChatSessionResponse):
    messages: list[ChatMessageResponse] = []


class AgentInfoResponse(BaseModel):
    name: str
    display_name: str
    description: str
    capabilities: list[str]
    data_sources: list[str]


class AgentRunRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None
    target_agent: str | None = None
    require_approval_for_sensitive: bool = True


class AgentApprovalRequest(BaseModel):
    approved: bool
    comment: str | None = Field(default=None, max_length=1000)


class AgentExecutionResponse(BaseModel):
    id: str
    user_id: str
    session_id: str | None
    query: str
    supervisor_route: str
    agents_invoked: list[str]
    tool_calls: list[dict[str, Any]]
    trace_steps: list[dict[str, Any]]
    status: str
    requires_approval: bool
    approval_status: str | None
    approval_comment: str | None
    final_answer: str | None
    error_message: str | None
    duration_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}
