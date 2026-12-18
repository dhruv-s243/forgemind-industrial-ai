import math
import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.rag.service import RAGService
from app.core.config import get_settings
from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.models.document import Document, DocumentProcessingJob
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentOCRRequest,
    DocumentReindexRequest,
    DocumentResponse,
    DocumentVerifyRequest,
)
from app.services.audit_service import record_audit_log
from app.services.document_processor import DocumentProcessorService

router = APIRouter(prefix="/documents", tags=["Documents & OCR"])


def _can_access_document(doc: Document, role: str) -> bool:
    return role == "admin" or role in (doc.allowed_roles or [])


@router.post("/upload", response_model=DocumentDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    doc_category: str = Form(default="General"),
    allowed_roles: str = Form(default="admin,manager,engineer,viewer"),
    ocr_provider: str = Form(default="auto"),
    chunk_size: int = Form(default=800),
    chunk_overlap: int = Form(default=120),
    auto_index: bool = Form(default=True),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> DocumentDetailResponse:
    settings = get_settings()
    settings.ensure_directories()
    processor = DocumentProcessorService()

    filename = Path(file.filename or "unnamed.txt").name
    content = await file.read()
    try:
        ext, sha256 = processor.validate_upload(filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    roles_list = [r.strip() for r in allowed_roles.split(",") if r.strip()]
    if not roles_list:
        roles_list = ["admin", "manager", "engineer", "viewer"]

    doc_id = str(uuid.uuid4())
    storage_name = f"{doc_id}{ext}"
    storage_path = Path(settings.upload_dir) / storage_name
    storage_path.write_bytes(content)

    # 1. Run decoupled Document Intelligence / OCR pipeline
    started = datetime.now(UTC)
    extracted = processor.process_file(storage_path, ocr_provider=ocr_provider)
    completed = datetime.now(UTC)

    doc = Document(
        id=doc_id,
        title=(title or Path(filename).stem).strip(),
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        storage_path=str(storage_path),
        sha256_hash=sha256,
        doc_category=doc_category,
        classification=extracted.classification,
        verification_status="pending_review",
        allowed_roles=roles_list,
        extracted_metadata=extracted.metadata,
        chunk_size=max(100, min(chunk_size, 4000)),
        chunk_overlap=max(0, min(chunk_overlap, 1000)),
        uploaded_by_id=auth.user.id,
    )
    db.add(doc)
    await db.flush()

    ocr_job = DocumentProcessingJob(
        document_id=doc.id,
        job_type="ocr_extract" if extracted.ocr_used else "text_extract",
        status="completed",
        ocr_provider=extracted.ocr_provider,
        extracted_text_preview=extracted.full_text[:1500],
        structured_output={
            "classification": extracted.classification,
            "metadata": extracted.metadata,
        },
        started_at=started,
        completed_at=completed,
    )
    db.add(ocr_job)

    # 2. Index into ChromaDB RAG store if requested and text is present
    if auto_index and extracted.full_text:
        idx_started = datetime.now(UTC)
        rag = RAGService()
        chunk_count = rag.index_document(
            document_id=doc.id,
            title=doc.title,
            filename=doc.filename,
            doc_category=doc.doc_category,
            allowed_roles=doc.allowed_roles,
            pages=extracted.pages,
            chunk_size=doc.chunk_size,
            chunk_overlap=doc.chunk_overlap,
        )
        doc.chunk_count = chunk_count
        doc.indexed_at = datetime.now(UTC)
        db.add(
            DocumentProcessingJob(
                document_id=doc.id,
                job_type="rag_index",
                status="completed",
                structured_output={"chunks_indexed": chunk_count},
                started_at=idx_started,
                completed_at=doc.indexed_at,
            )
        )

    await record_audit_log(
        db,
        action="document.upload",
        resource_type="document",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=doc.id,
        details={
            "filename": doc.filename,
            "classification": doc.classification,
            "chunks": doc.chunk_count,
            "ocr_used": extracted.ocr_used,
        },
    )
    await db.commit()

    loaded = (
        await db.execute(select(Document).options(selectinload(Document.jobs)).where(Document.id == doc.id))
    ).scalar_one()
    return DocumentDetailResponse.model_validate(loaded)


@router.get("", response_model=PaginatedResponse[DocumentResponse])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_READ)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[DocumentResponse]:
    stmt = select(Document).order_by(Document.created_at.desc())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Document.title.ilike(pattern) | Document.filename.ilike(pattern))
    if category:
        stmt = stmt.where(Document.doc_category == category)
    if verification_status:
        stmt = stmt.where(Document.verification_status == verification_status)

    all_docs = (await db.execute(stmt)).scalars().all()
    authorized = [d for d in all_docs if _can_access_document(d, auth.role)]
    total = len(authorized)
    paged = authorized[(page - 1) * page_size : page * page_size]
    return PaginatedResponse(
        items=[DocumentResponse.model_validate(d) for d in paged],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: str,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_READ)),
    db: AsyncSession = Depends(get_db),
) -> DocumentDetailResponse:
    doc = (
        await db.execute(
            select(Document).options(selectinload(Document.jobs)).where(Document.id == document_id)
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if not _can_access_document(doc, auth.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Document access denied.")
    return DocumentDetailResponse.model_validate(doc)


@router.post("/{document_id}/ocr", response_model=DocumentDetailResponse)
async def run_document_ocr(
    document_id: str,
    payload: DocumentOCRRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> DocumentDetailResponse:
    doc = (
        await db.execute(
            select(Document).options(selectinload(Document.jobs)).where(Document.id == document_id)
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    processor = DocumentProcessorService()
    started = datetime.now(UTC)
    extracted = processor.process_file(Path(doc.storage_path), ocr_provider=payload.ocr_provider)
    doc.classification = extracted.classification
    doc.extracted_metadata = extracted.metadata
    db.add(
        DocumentProcessingJob(
            document_id=doc.id,
            job_type="ocr_extract",
            status="completed",
            ocr_provider=extracted.ocr_provider or payload.ocr_provider,
            extracted_text_preview=extracted.full_text[:1500],
            structured_output={
                "classification": extracted.classification,
                "metadata": extracted.metadata,
            },
            started_at=started,
            completed_at=datetime.now(UTC),
        )
    )
    await db.commit()
    await db.refresh(doc)
    loaded = (
        await db.execute(select(Document).options(selectinload(Document.jobs)).where(Document.id == doc.id))
    ).scalar_one()
    return DocumentDetailResponse.model_validate(loaded)


@router.post("/{document_id}/verify", response_model=DocumentResponse)
async def verify_document(
    document_id: str,
    payload: DocumentVerifyRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_VERIFY)),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    doc.verification_status = payload.status
    doc.verification_notes = payload.notes
    doc.verified_by_id = auth.user.id
    await record_audit_log(
        db,
        action="document.verify",
        resource_type="document",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=doc.id,
        details={"status": payload.status, "notes": payload.notes},
    )
    await db.commit()
    return DocumentResponse.model_validate(doc)


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
async def reindex_document(
    document_id: str,
    payload: DocumentReindexRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_WRITE)),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    processor = DocumentProcessorService()
    extracted = processor.process_file(Path(doc.storage_path))
    rag = RAGService()
    chunk_count = rag.index_document(
        document_id=doc.id,
        title=doc.title,
        filename=doc.filename,
        doc_category=doc.doc_category,
        allowed_roles=doc.allowed_roles,
        pages=extracted.pages,
        chunk_size=payload.chunk_size,
        chunk_overlap=payload.chunk_overlap,
    )
    doc.chunk_size = payload.chunk_size
    doc.chunk_overlap = payload.chunk_overlap
    doc.chunk_count = chunk_count
    doc.indexed_at = datetime.now(UTC)
    db.add(
        DocumentProcessingJob(
            document_id=doc.id,
            job_type="rag_reindex",
            status="completed",
            structured_output={"chunks_indexed": chunk_count},
            started_at=doc.indexed_at,
            completed_at=doc.indexed_at,
        )
    )
    await db.commit()
    return DocumentResponse.model_validate(doc)


@router.delete("/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: str,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.DOCS_DELETE)),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    RAGService().delete_document(doc.id)
    file_path = Path(doc.storage_path)
    if file_path.exists():
        file_path.unlink(missing_ok=True)

    await record_audit_log(
        db,
        action="document.delete",
        resource_type="document",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=doc.id,
        details={"filename": doc.filename},
    )
    await db.delete(doc)
    await db.commit()
    return MessageResponse(message="Document and vector embeddings deleted.")
