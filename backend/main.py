
from datetime import datetime
import logging
import os
from typing import Optional

from services.energy_recommendation_service import EnergyRecommendationService
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient, DESCENDING
from routes.maintenance import router as maintenance_router
from routes.occupancy import router as occupancy_router
from routes.occupancy_forecast import router as occupancy_forecast_router
from routes.security import router as security_router
from routes.cost_optimization import router as cost_router
from routes.facility_intelligence import router as facility_intelligence_router
from routes.reports import router as reports_router

from agents.energy_agent import EnergyAgent

logger = logging.getLogger(__name__)


# =========================================================
# 1. MONGODB CONNECTION
# =========================================================

MONGO_URL = (
    os.getenv("MONGODB_URI")
    or os.getenv("MONGO_URL")
    or "mongodb://127.0.0.1:27017/"
)
DATABASE_NAME = os.getenv("MONGODB_DATABASE", "facilityops")

client = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]

readings_collection = db["energy_readings"]
anomalies_collection = db["energy_anomalies"]
events_collection = db["anomaly_events"]


# =========================================================
# 2. FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title="FacilityOps API",
    description="Energy Intelligence and Building Operations API",
    version="1.0.0"
)
app.include_router(maintenance_router)
app.include_router(occupancy_router)
app.include_router(occupancy_forecast_router)
app.include_router(security_router)
app.include_router(cost_router)
app.include_router(facility_intelligence_router)
app.include_router(reports_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:3000,http://localhost:5173,http://localhost:8081",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# =========================================================
# 3. ENERGY AGENT INITIALIZATION
# =========================================================

energy_agent = EnergyAgent()


# =========================================================
# 4. REQUEST MODELS
# =========================================================

class AgentChatRequest(BaseModel):

    message: str = Field(
        ...,
        min_length=1,
        max_length=2000
    )

    conversation_id: Optional[str] = Field(
        default=None,
        max_length=100
    )


# =========================================================
# 5. HELPER FUNCTIONS
# =========================================================

def serialize_document(document):
    """Convert MongoDB document into JSON-friendly format."""

    if document is None:
        return None

    document = dict(document)

    if "_id" in document:
        document["_id"] = str(document["_id"])

    for key, value in document.items():
        if isinstance(value, datetime):
            document[key] = value.isoformat()

    return document


def build_date_filter(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
):
    """Build MongoDB timestamp filter."""

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="start_date must be earlier than or equal to end_date"
        )

    date_filter = {}

    if start_date or end_date:

        date_filter["Timestamp"] = {}

        if start_date:
            date_filter["Timestamp"]["$gte"] = start_date

        if end_date:
            date_filter["Timestamp"]["$lte"] = end_date

    return date_filter


# =========================================================
# 6. ROOT ENDPOINT
# =========================================================

@app.get("/")
def home():

    return {
        "message": "Welcome to FacilityOps API",
        "status": "running",
        "database": DATABASE_NAME
    }


# =========================================================
# 7. GENERAL HEALTH CHECK
# =========================================================

@app.get("/api/health")
def health_check():

    try:

        client.admin.command("ping")

        return {
            "status": "healthy",
            "mongodb": "connected"
        }

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail=f"MongoDB connection failed: {str(error)}"
        )


# =========================================================
# 8. DASHBOARD SUMMARY
# =========================================================

@app.get("/api/dashboard/summary")
def dashboard_summary():

    try:

        total_readings = readings_collection.count_documents({})
        total_anomalies = anomalies_collection.count_documents({})
        total_events = events_collection.count_documents({})

        latest_reading = readings_collection.find_one(
            {},
            {"_id": 0},
            sort=[("Timestamp", DESCENDING)]
        )

        peak_demand = readings_collection.find_one(
            {},
            {"_id": 0},
            sort=[("Demand (MW)", DESCENDING)]
        )

        average_result = list(
            readings_collection.aggregate([
                {
                    "$group": {
                        "_id": None,

                        "average_demand": {
                            "$avg": "$Demand (MW)"
                        },

                        "average_wind": {
                            "$avg": "$Wind (MW)"
                        },

                        "average_solar": {
                            "$avg": "$Solar (MW)"
                        }
                    }
                }
            ])
        )

        averages = average_result[0] if average_result else {}

        return {
            "total_readings": total_readings,
            "total_anomalies": total_anomalies,
            "total_anomaly_events": total_events,

            "latest_reading": serialize_document(latest_reading),
            "peak_demand": serialize_document(peak_demand),

            "averages": {
                "demand_mw": averages.get("average_demand"),
                "wind_mw": averages.get("average_wind"),
                "solar_mw": averages.get("average_solar")
            }
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# =========================================================
# 9. GET ENERGY READINGS WITH PAGINATION
# =========================================================

@app.get("/api/energy/readings")
def get_energy_readings(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):

    try:

        filters = build_date_filter(start_date, end_date)

        total = readings_collection.count_documents(filters)

        records = list(
            readings_collection.find(
                filters,
                {"_id": 0}
            )
            .sort("Timestamp", DESCENDING)
            .skip(skip)
            .limit(limit)
        )

        records = [
            serialize_document(record)
            for record in records
        ]

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving energy readings: {str(error)}"
        )


# =========================================================
# 10. GET ENERGY ANOMALIES WITH PAGINATION
# =========================================================

@app.get("/api/energy/anomalies")
def get_energy_anomalies(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):

    try:

        filters = build_date_filter(start_date, end_date)

        total = anomalies_collection.count_documents(filters)

        records = list(
            anomalies_collection.find(
                filters,
                {"_id": 0}
            )
            .sort("Timestamp", DESCENDING)
            .skip(skip)
            .limit(limit)
        )

        records = [
            serialize_document(record)
            for record in records
        ]

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving energy anomalies: {str(error)}"
        )


# =========================================================
# 11. GET ANOMALY EVENTS WITH PAGINATION
# =========================================================

@app.get("/api/energy/events")
def get_energy_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):

    try:

        total = events_collection.count_documents({})

        records = list(
            events_collection.find(
                {},
                {"_id": 0}
            )
            .sort("Start_Time", DESCENDING)
            .skip(skip)
            .limit(limit)
        )

        records = [
            serialize_document(record)
            for record in records
        ]

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving anomaly events: {str(error)}"
        )


# =========================================================
# 12. ENERGY AGENT HEALTH CHECK
# =========================================================

@app.get("/api/agent/health")
def agent_health():

    try:

        from services.energy_data_service import EnergyDataService
        from services.gemini_service import resolve_gemini_model_name
        from agents.graph_builder import checkpoint_client

        service = EnergyDataService()

        try:
            service.check_connection()
            checkpoint_client.admin.command("ping")
            checkpoint_count = checkpoint_client["facilityops_memory"]["checkpoints"].count_documents({})
        finally:
            service.close()

        return {
            "status": "healthy",
            "agent": "LangGraph Energy Agent",
            "langgraph": "configured",
            "mongodb": "connected",
            "provider": "gemini",
            "model": resolve_gemini_model_name(),
            "llm_configured": bool(
                os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
            ),
            "memory": "MongoDB checkpointing enabled",
            "memory_checkpoints": checkpoint_count,
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Energy Agent health check failed")

        raise HTTPException(
            status_code=503,
            detail="Energy Agent health check failed; inspect backend logs."
        )


# =========================================================
# 13. ENERGY AGENT CHAT
# =========================================================

@app.post("/api/agent/chat")
def agent_chat(request: AgentChatRequest):

    message = request.message.strip()

    if not message:

        raise HTTPException(
            status_code=422,
            detail="Message cannot be empty."
        )

    try:

        result = energy_agent.chat(
            message=message,
            conversation_id=request.conversation_id
        )

        if result.get("error"):
            logger.error(
                "Energy Agent returned an error conversation_id=%s intent=%s error=%s",
                result.get("conversation_id"),
                result.get("intent"),
                result.get("error"),
            )

            raise HTTPException(
                status_code=500,
                detail="Energy Agent encountered an internal error."
            )

        return result

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Energy Agent error: {str(error)}"
        )

# =========================================================
# ENERGY RECOMMENDATIONS
# =========================================================

@app.get("/api/recommendations")
def get_energy_recommendations():

    try:
        service = EnergyRecommendationService()
        result = service.generate_recommendations()
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate energy recommendations: {str(error)}"
        )