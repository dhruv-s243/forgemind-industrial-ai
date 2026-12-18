from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(
        pattern=r"^(daily_production|inventory_summary|maintenance_summary|purchase_orders|operational_ai)$"
    )
    export_format: str = Field(pattern=r"^(pdf|xlsx|csv)$")
    title: str | None = Field(default=None, max_length=200)
    filters: dict[str, Any] = Field(default_factory=dict)


class ReportResponse(BaseModel):
    id: str
    title: str
    report_type: str
    export_format: str
    filters: dict[str, Any]
    data_source: str
    file_size: int
    status: str
    source_references: list[str]
    generated_by_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationResponse(BaseModel):
    id: str
    category: str
    severity: str
    title: str
    message: str
    source: str
    is_read: bool
    metadata_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    id: str
    user_id: str | None
    username: str | None
    action: str
    resource_type: str
    resource_id: str | None
    ip_address: str | None
    status: str
    details: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class SystemSettingsUpdateRequest(BaseModel):
    llm_provider: str | None = Field(default=None, pattern=r"^(local_rule|ollama|openai)$")
    llm_model: str | None = None
    embedding_provider: str | None = Field(
        default=None, pattern=r"^(deterministic|sentence_transformers|ollama)$"
    )
    default_chunk_size: int | None = Field(default=None, ge=100, le=4000)
    default_chunk_overlap: int | None = Field(default=None, ge=0, le=1000)
    rag_top_k: int | None = Field(default=None, ge=1, le=20)
    rag_min_score: float | None = Field(default=None, ge=0.0, le=1.0)
    ocr_provider: str | None = Field(default=None, pattern=r"^(auto|tesseract|paddleocr|fallback)$")
