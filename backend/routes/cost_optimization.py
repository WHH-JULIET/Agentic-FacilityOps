from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from services.cost_optimization_service import CostOptimizationService


router = APIRouter(prefix="/api/cost", tags=["Cost Optimization"])


class RecommendationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(Open|In Progress|Implemented|Rejected)$")


@router.get("/summary")
def cost_summary(facility_id: Optional[str] = None, start_period: Optional[str] = None, end_period: Optional[str] = None):
    service = CostOptimizationService()
    try:
        return service.summary(facility_id, start_period, end_period)
    finally:
        service.close()


@router.get("/breakdown")
def cost_breakdown(facility_id: Optional[str] = None, start_period: Optional[str] = None, end_period: Optional[str] = None):
    service = CostOptimizationService()
    try:
        return service.breakdown(facility_id, start_period, end_period)
    finally:
        service.close()


@router.post("/analyze")
def analyze_costs(facility_id: Optional[str] = None):
    service = CostOptimizationService()
    try:
        return service.analyze(facility_id)
    finally:
        service.close()


@router.get("/recommendations")
def get_recommendations(facility_id: Optional[str] = None, status: Optional[str] = None):
    service = CostOptimizationService()
    try:
        return service.recommendations_list(facility_id, status)
    finally:
        service.close()


@router.patch("/recommendations/{recommendation_id}")
def update_recommendation(recommendation_id: str, payload: RecommendationStatusUpdate):
    service = CostOptimizationService()
    try:
        result = service.update_recommendation(recommendation_id, payload.status)
        if not result:
            raise HTTPException(status_code=404, detail="Cost recommendation not found")
        return result
    finally:
        service.close()


@router.get("/budget")
def get_budget(facility_id: Optional[str] = None):
    service = CostOptimizationService()
    try:
        return service.budget(facility_id)
    finally:
        service.close()


@router.get("/facilities")
def get_cost_facilities():
    service = CostOptimizationService()
    try:
        return {"count": len(service.facilities()), "facilities": service.facilities(), "data_source": "simulated"}
    finally:
        service.close()
