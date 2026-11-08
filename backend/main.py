
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient, DESCENDING

# -----------------------------
# MONGODB CONNECTION
# -----------------------------

MONGO_URL = "mongodb://localhost:27017/"
DATABASE_NAME = "facilityops"

client = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]

readings_collection = db["energy_readings"]
anomalies_collection = db["energy_anomalies"]
events_collection = db["anomaly_events"]


# -----------------------------
# FASTAPI APPLICATION
# -----------------------------

app = FastAPI(
    title="FacilityOps API",
    description="Energy Intelligence and Building Operations API",
    version="1.0.0"
)

# Allow frontend development servers to access the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8081"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# -----------------------------
# HELPER FUNCTION
# -----------------------------

def serialize_document(document):
    """Convert MongoDB document into JSON-friendly format."""

    if document is None:
        return None

    document["_id"] = str(document["_id"])
    return document


def build_date_filter(
    start_date: Optional[datetime],
    end_date: Optional[datetime]
):
    """Build MongoDB timestamp filter."""

    query = {}

    if start_date or end_date:
        query["Timestamp"] = {}

        if start_date:
            query["Timestamp"]["$gte"] = start_date

        if end_date:
            query["Timestamp"]["$lte"] = end_date

    return query


# -----------------------------
# ROOT ENDPOINT
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to FacilityOps API",
        "status": "running",
        "database": DATABASE_NAME
    }


# -----------------------------
# HEALTH CHECK
# -----------------------------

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


# -----------------------------
# DASHBOARD SUMMARY
# -----------------------------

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
            "latest_reading": latest_reading,
            "peak_demand": peak_demand,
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


# -----------------------------
# ENERGY READINGS
# -----------------------------

@app.get("/api/energy/readings")
def get_energy_readings(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):

    try:
        query = build_date_filter(start_date, end_date)

        records = list(
            readings_collection.find(
                query,
                {"_id": 0}
            )
            .sort("Timestamp", DESCENDING)
            .limit(limit)
        )

        return {
            "count": len(records),
            "data": records
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# -----------------------------
# DETECTED ANOMALIES
# -----------------------------

@app.get("/api/energy/anomalies")
def get_energy_anomalies(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(default=100, ge=1, le=1000)
):

    try:
        query = build_date_filter(start_date, end_date)

        records = list(
            anomalies_collection.find(
                query,
                {"_id": 0}
            )
            .sort("Timestamp", DESCENDING)
            .limit(limit)
        )

        return {
            "count": len(records),
            "data": records
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# -----------------------------
# ANOMALY EVENTS
# -----------------------------

@app.get("/api/energy/events")
def get_anomaly_events(
    limit: int = Query(default=100, ge=1, le=1000)
):

    try:
        records = list(
            events_collection.find(
                {},
                {"_id": 0}
            )
            .sort("Start_Time", DESCENDING)
            .limit(limit)
        )

        return {
            "count": len(records),
            "data": records
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
