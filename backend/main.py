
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
        "http://localhost:8081",
        "http://localhost:8443",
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


def build_date_filter(start_date=None, end_date=None):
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


# ==========================================
# GET ENERGY READINGS WITH PAGINATION
# ==========================================

@app.get("/api/energy/readings")
def get_energy_readings(
    start_date: datetime = None,
    end_date: datetime = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    try:
        filters = build_date_filter(start_date, end_date)

        total = readings_collection.count_documents(filters)

        records = list(
            readings_collection.find(filters, {"_id": 0})
            .sort("Timestamp", -1)
            .skip(skip)
            .limit(limit)
        )

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving energy readings: {str(e)}"
        )


# ==========================================
# GET ENERGY ANOMALIES WITH PAGINATION
# ==========================================

@app.get("/api/energy/anomalies")
def get_energy_anomalies(
    start_date: datetime = None,
    end_date: datetime = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    try:
        filters = build_date_filter(start_date, end_date)

        total = anomalies_collection.count_documents(filters)

        records = list(
            anomalies_collection.find(filters, {"_id": 0})
            .sort("Timestamp", -1)
            .skip(skip)
            .limit(limit)
        )

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving energy anomalies: {str(e)}"
        )

# ==========================================
# GET ANOMALY EVENTS WITH PAGINATION
# ==========================================

@app.get("/api/energy/events")
def get_energy_events(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    try:
        total = events_collection.count_documents({})

        records = list(
            events_collection.find({}, {"_id": 0})
            .sort("Start_Time", -1)
            .skip(skip)
            .limit(limit)
        )

        return {
            "total": total,
            "count": len(records),
            "skip": skip,
            "limit": limit,
            "data": records
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving anomaly events: {str(e)}"
        )