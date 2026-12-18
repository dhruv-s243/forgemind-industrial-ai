from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentJobResponse(BaseModel):
    id: str
    document_id: str
    job_type: str
    status: str
    ocr_provider: str | None
    extracted_text_preview: str | None
    structured_output: dict[str, Any]
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    content_type: str
    file_size: int
    doc_category: str
    classification: str
    verification_status: str
    verification_notes: str | None
    allowed_roles: list[str]
    extracted_metadata: dict[str, Any]
    chunk_count: int
    chunk_size: int
    chunk_overlap: int
    indexed_at: datetime | None
    uploaded_by_id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentDetailResponse(DocumentResponse):
    jobs: list[DocumentJobResponse] = []


class DocumentVerifyRequest(BaseModel):
    status: str = Field(pattern=r"^(verified|rejected|pending_review)$")
    notes: str | None = Field(default=None, max_length=1000)


class DocumentReindexRequest(BaseModel):
    chunk_size: int = Field(default=800, ge=100, le=4000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)


class DocumentOCRRequest(BaseModel):
    ocr_provider: str = Field(default="auto", pattern=r"^(auto|tesseract|paddleocr|fallback)$")
