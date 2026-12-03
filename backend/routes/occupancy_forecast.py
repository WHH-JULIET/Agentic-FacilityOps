
from datetime import datetime, timedelta
from statistics import median

from fastapi import APIRouter, HTTPException, Query

from services.occupancy_service import OccupancyService


router = APIRouter(
    prefix="/api/occupancy-forecast",
    tags=["Occupancy Forecasting"]
)

service = OccupancyService()


def predict_occupancy(history, target_time, capacity):
    matching = [
        record["occupancy_count"]
        for record in history
        if (
            record["timestamp"].weekday() == target_time.weekday()
            and record["timestamp"].hour == target_time.hour
        )
    ]

    if len(matching) >= 2:
        prediction = median(matching[-4:])
        model = "Weekday + Hour"

    else:
        same_hour = [
            record["occupancy_count"]
            for record in history
            if record["timestamp"].hour == target_time.hour
        ]

        if same_hour:
            prediction = median(same_hour[-8:])
            model = "Same-hour fallback"
        elif history:
            prediction = history[-1]["occupancy_count"]
            model = "Latest-reading fallback"
        else:
            return None, "Insufficient data"

    prediction = max(0, min(float(prediction), capacity * 1.25))

    return round(prediction, 2), model


@router.get("/{facility_id}/{zone_id}")
def forecast_occupancy(
    facility_id: str,
    zone_id: str,
    hours: int = Query(default=24, ge=1, le=72)
):
    zone = service.zones.find_one(
        {
            "facility_id": facility_id,
            "zone_id": zone_id
        },
        {"_id": 0}
    )

    if not zone:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    latest = service.readings.find_one(
        {
            "facility_id": facility_id,
            "zone_id": zone_id
        },
        sort=[("timestamp", -1)]
    )

    if not latest:
        raise HTTPException(
            status_code=404,
            detail="No occupancy readings available"
        )

    capacity = latest["capacity"]

    history_start = datetime.now() - timedelta(days=90)

    history = list(
        service.readings.find(
            {
                "facility_id": facility_id,
                "zone_id": zone_id,
                "timestamp": {"$gte": history_start}
            },
            {"_id": 0}
        ).sort("timestamp", 1)
    )

    if len(history) < 24:
        raise HTTPException(
            status_code=400,
            detail="Insufficient historical readings for forecasting"
        )

    start_time = datetime.now().replace(
        minute=0,
        second=0,
        microsecond=0
    ) + timedelta(hours=1)

    forecasts = []
    model_used = None

    for offset in range(hours):
        target_time = start_time + timedelta(hours=offset)

        prediction, model = predict_occupancy(
            history,
            target_time,
            capacity
        )

        if prediction is None:
            continue

        utilization = round(
            (prediction / capacity) * 100,
            2
        ) if capacity > 0 else 0

        forecasts.append({
            "timestamp": target_time,
            "predicted_occupancy": prediction,
            "capacity": capacity,
            "utilization_percentage": utilization,
            "overcrowding_risk": prediction > capacity
        })

        model_used = model

    return {
        "facility_id": facility_id,
        "zone_id": zone_id,
        "zone_name": zone.get("zone_name", zone_id),
        "forecast_hours": hours,
        "model": model_used,
        "forecast": forecasts,
        "data_source": "historical simulated occupancy readings",
        "note": "Experimental historical-pattern forecast; accuracy is not guaranteed."
    }
