import asyncio
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select

from app.ai.rag.service import RAGService
from app.core.logging import get_logger
from app.database.session import get_session_factory
from app.integrations.sap.service import SAPService
from app.models.document import Document, DocumentProcessingJob
from app.models.operations import Notification
from app.services.document_processor import DocumentProcessorService
from app.services.report_service import ReportGenerationService
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


async def _index_document_async(document_id: str) -> dict[str, object]:
    factory = get_session_factory()
    async with factory() as db:
        doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
        if not doc:
            return {"status": "not_found", "document_id": document_id}
        processor = DocumentProcessorService()
        extracted = processor.process_file(Path(doc.storage_path))
        chunks = RAGService().index_document(
            document_id=doc.id,
            title=doc.title,
            filename=doc.filename,
            doc_category=doc.doc_category,
            allowed_roles=doc.allowed_roles,
            pages=extracted.pages,
            chunk_size=doc.chunk_size,
            chunk_overlap=doc.chunk_overlap,
        )
        doc.chunk_count = chunks
        doc.indexed_at = datetime.now(UTC)
        db.add(
            DocumentProcessingJob(
                document_id=doc.id,
                job_type="celery_rag_index",
                status="completed",
                structured_output={"chunks_indexed": chunks},
                started_at=doc.indexed_at,
                completed_at=doc.indexed_at,
            )
        )
        await db.commit()
        return {"status": "completed", "document_id": document_id, "chunks": chunks}


async def _evaluate_alerts_async() -> dict[str, int]:
    factory = get_session_factory()
    async with factory() as db:
        sap = SAPService(db)
        low_stock = await sap.get_inventory(low_stock_only=True, limit=50)
        created = 0
        for item in low_stock.items:
            db.add(
                Notification(
                    user_id=None,
                    category="low_stock",
                    severity="warning",
                    title=f"Scheduled Low-Stock Alert: {item['material_id']}",
                    message=f"{item['material_name']} at {item['available_qty']} {item['uom']} (< {item['reorder_point']}).",
                    source="celery_beat_monitor",
                    metadata_json=item,
                )
            )
            created += 1
        await db.commit()
        return {"alerts_created": created}


async def _generate_report_async(user_id: str, report_type: str, export_format: str) -> dict[str, str]:
    factory = get_session_factory()
    async with factory() as db:
        report = await ReportGenerationService(db).generate_report(
            user_id=user_id,
            report_type=report_type,
            export_format=export_format,
        )
        await db.commit()
        return {"report_id": report.id, "file_path": report.file_path}


@celery_app.task(name="app.workers.tasks.process_and_index_document_task")
def process_and_index_document_task(document_id: str) -> dict[str, object]:
    logger.info("celery_indexing_document", document_id=document_id)
    return asyncio.run(_index_document_async(document_id))


@celery_app.task(name="app.workers.tasks.evaluate_operational_alerts_task")
def evaluate_operational_alerts_task() -> dict[str, int]:
    return asyncio.run(_evaluate_alerts_async())


@celery_app.task(name="app.workers.tasks.generate_scheduled_report_task")
def generate_scheduled_report_task(
    user_id: str, report_type: str = "daily_production", export_format: str = "pdf"
) -> dict[str, str]:
    return asyncio.run(_generate_report_async(user_id, report_type, export_format))
