
from datetime import datetime
from typing import Optional

import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)
from services.maintenance_planning_service import MaintenancePlanningService
from fastapi import APIRouter, HTTPException, Query
from pymongo import MongoClient, DESCENDING
from services.maintenance_health_service import MaintenanceHealthService
from agents.maintenance_agent import ask_maintenance_agent
from pydantic import BaseModel

class MaintenanceChatRequest(BaseModel):
    question: str
# =====================================================
# MONGODB
# =====================================================

client = MongoClient(
    "mongodb://localhost:27017/",
    serverSelectionTimeoutMS=5000
)

db = client["facilityops"]

assets_collection = db["maintenance_assets"]
readings_collection = db["asset_sensor_readings"]


# =====================================================
# ROUTER
# =====================================================

router = APIRouter(
    prefix="/api/maintenance",
    tags=["Predictive Maintenance"]
)


# =====================================================
# GET ALL ASSETS WITH LATEST SENSOR READING
# =====================================================

@router.get("/assets")
def get_assets():

    assets = list(assets_collection.find({}, {"_id": 0}))

    for asset in assets:

        latest_reading = readings_collection.find_one(
            {"asset_id": asset["asset_id"]},
            {"_id": 0},
            sort=[("timestamp", DESCENDING)]
        )

        asset["latest_reading"] = latest_reading

    return {
        "total": len(assets),
        "data": assets
    }


# =====================================================
# GET ONE ASSET
# =====================================================

@router.get("/assets/{asset_id}")
def get_asset(asset_id: str):

    asset = assets_collection.find_one(
        {"asset_id": asset_id},
        {"_id": 0}
    )

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    latest_reading = readings_collection.find_one(
        {"asset_id": asset_id},
        {"_id": 0},
        sort=[("timestamp", DESCENDING)]
    )

    asset["latest_reading"] = latest_reading

    return asset


# =====================================================
# GET SENSOR READINGS
# =====================================================

@router.get("/readings")
def get_readings(
    asset_id: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):

    query = {}

    if asset_id:
        query["asset_id"] = asset_id

    readings = list(
        readings_collection.find(
            query,
            {"_id": 0}
        )
        .sort("timestamp", DESCENDING)
        .limit(limit)
    )

    return {
        "total": len(readings),
        "data": readings
    }

# =====================================================
# EQUIPMENT HEALTH
# =====================================================

@router.get("/health")
def get_all_asset_health():

    service = MaintenanceHealthService()

    try:
        results = service.get_all_health()

        healthy = sum(
            1 for item in results
            if item["status"] == "Healthy"
        )

        good = sum(
            1 for item in results
            if item["status"] == "Good"
        )

        warning = sum(
            1 for item in results
            if item["status"] == "Warning"
        )

        critical = sum(
            1 for item in results
            if item["status"] == "Critical"
        )

        return {
            "total_assets": len(results),
            "distribution": {
                "healthy": healthy,
                "good": good,
                "warning": warning,
                "critical": critical
            },
            "data": results
        }

    finally:
        service.close()


@router.get("/health/{asset_id}")
def get_one_asset_health(asset_id: str):

    service = MaintenanceHealthService()

    try:
        result = service.get_asset_health(asset_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Asset not found"
            )

        return result

    finally:
        service.close()

# =====================================================
# MAINTENANCE PLANNING
# =====================================================

@router.post("/planning/refresh")
def refresh_maintenance_plans():

    service = MaintenancePlanningService()

    try:
        return service.generate_plans()

    finally:
        service.close()


@router.get("/schedule")
def get_maintenance_schedule():

    service = MaintenancePlanningService()

    try:
        schedules = service.get_schedules()

        return {
            "total": len(schedules),
            "data": schedules
        }

    finally:
        service.close()


@router.get("/alerts")
def get_maintenance_alerts():

    service = MaintenancePlanningService()

    try:
        alerts = service.get_alerts()

        return {
            "total": len(alerts),
            "data": alerts
        }

    finally:
        service.close()

# =====================================================
# WORK ORDER RECOMMENDATIONS
# =====================================================

@router.get("/work-orders")
def get_maintenance_work_orders():

    service = MaintenancePlanningService()

    try:
        work_orders = service.get_work_orders()

        return {
            "total": len(work_orders),
            "data": work_orders
        }

    finally:
        service.close()
# =====================================================
# CREATE WORK ORDER
# =====================================================

@router.post("/work-orders")
def create_work_order(asset_id: str):

    service = MaintenancePlanningService()

    try:
        result = service.create_work_order(asset_id)

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Asset not found"
            )

        result.pop("_id", None)

        return result

    finally:
        service.close()
        
# =====================================================
# MAINTENANCE AGENT
# =====================================================

@router.post("/agent/chat")
def maintenance_agent_chat(request: MaintenanceChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:

        answer = ask_maintenance_agent(question)

        return {
            "question": question,
            "answer": answer,
            "agent": "Maintenance Agent"
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )