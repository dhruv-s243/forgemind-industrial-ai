import math
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import AuthenticatedUser, require_permission
from app.core.permissions import PermissionCode
from app.database.session import get_db
from app.models.operations import Report
from app.schemas.common import PaginatedResponse
from app.schemas.operations import ReportGenerateRequest, ReportResponse
from app.services.audit_service import record_audit_log
from app.services.report_service import ReportGenerationService

router = APIRouter(prefix="/reports", tags=["Reports"])

MEDIA_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
}


@router.post("/generate", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
async def generate_report(
    payload: ReportGenerateRequest,
    auth: AuthenticatedUser = Depends(require_permission(PermissionCode.REPORTS_GENERATE)),
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    svc = ReportGenerationService(db)
    report = await svc.generate_report(
        user_id=auth.user.id,
        report_type=payload.report_type,
        export_format=payload.export_format,
        title=payload.title,
        filters=payload.filters,
    )
    await record_audit_log(
        db,
        action="report.generate",
        resource_type="report",
        user_id=auth.user.id,
        username=auth.user.username,
        resource_id=report.id,
        details={"type": payload.report_type, "format": payload.export_format},
    )
    await db.commit()
    await db.refresh(report)
    return ReportResponse.model_validate(report)


@router.get("", response_model=PaginatedResponse[ReportResponse])
async def list_reports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ReportResponse]:
    total = (await db.execute(select(func.count(Report.id)))).scalar_one()
    rows = (
        (
            await db.execute(
                select(Report)
                .order_by(Report.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return PaginatedResponse(
        items=[ReportResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    _: AuthenticatedUser = Depends(require_permission(PermissionCode.ANALYTICS_READ)),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    report = (await db.execute(select(Report).where(Report.id == report_id))).scalar_one_or_none()
    if not report or not Path(report.file_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file not found.")
    safe_name = f"{report.report_type}_{report.id[:8]}.{report.export_format}"
    return FileResponse(
        path=report.file_path,
        media_type=MEDIA_TYPES.get(report.export_format, "application/octet-stream"),
        filename=safe_name,
    )
