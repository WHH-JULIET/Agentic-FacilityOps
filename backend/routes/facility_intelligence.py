from typing import Optional

from fastapi import APIRouter, Query

from agents.facility_intelligence_agent import facility_intelligence_graph
from services.facility_intelligence_service import FacilityIntelligenceService


router = APIRouter(prefix="/api/facility-intelligence", tags=["Facility Intelligence"])


@router.post("/analyze")
def analyze_facility(facility_id: str = "FAC-001"):
    result = facility_intelligence_graph.invoke({"facility_id": facility_id, "result": {}, "error": ""})
    if result.get("error"):
        return {"status": "failed", "facility_id": facility_id, "error": result["error"]}
    return result["result"]


@router.get("/summary")
def get_summary(facility_id: Optional[str] = None):
    service = FacilityIntelligenceService()
    try:
        return service.latest(facility_id) or {"facility_id": facility_id, "status": "no_analysis"}
    finally:
        service.close()


@router.get("/history")
def get_history(facility_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    service = FacilityIntelligenceService()
    try:
        return service.history_list(facility_id, limit)
    finally:
        service.close()


@router.get("/health")
def get_health(facility_id: Optional[str] = None):
    service = FacilityIntelligenceService()
    try:
        return service.health(facility_id)
    finally:
        service.close()
