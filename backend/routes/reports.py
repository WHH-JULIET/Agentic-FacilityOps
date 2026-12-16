from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from services.report_generation_service import ReportGenerationService


router = APIRouter(prefix="/api/reports", tags=["Facility Reports"])


class ReportRequest(BaseModel):
    report_type: str = Field(min_length=1, max_length=100)
    facility_id: str = Field(min_length=1, max_length=50)
    start_period: Optional[str] = None
    end_period: Optional[str] = None


@router.get("")
def list_reports(facility_id: Optional[str] = None):
    service = ReportGenerationService()
    try:
        return service.list_reports(facility_id)
    finally:
        service.close()


@router.post("/generate")
def generate_report(payload: ReportRequest):
    service = ReportGenerationService()
    try:
        return service.generate(payload.report_type, payload.facility_id, payload.start_period, payload.end_period)
    finally:
        service.close()


@router.get("/{report_id}")
def get_report(report_id: str):
    service = ReportGenerationService()
    try:
        report = service.get_report(report_id)
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        return report
    finally:
        service.close()


@router.get("/{report_id}/download")
def download_report(report_id: str, format: str = Query("pdf", pattern="^(pdf|csv)$")):
    service = ReportGenerationService()
    try:
        if format == "csv":
            content = service.csv_bytes(report_id)
            if content is None:
                raise HTTPException(status_code=404, detail="Report not found")
            return Response(content=content, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={report_id}.csv"})
        content = service.pdf_bytes(report_id)
        if content is None:
            raise HTTPException(status_code=404, detail="Report not found")
        return Response(content=content, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={report_id}.pdf"})
    finally:
        service.close()
