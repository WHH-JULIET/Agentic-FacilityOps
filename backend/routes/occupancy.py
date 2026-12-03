
from fastapi import APIRouter, HTTPException, Query

from services.occupancy_service import OccupancyService

router = APIRouter(
    prefix="/api/occupancy",
    tags=["Occupancy Intelligence"]
)

service = OccupancyService()


@router.get("/facilities")
def get_facilities():
    return {
        "count": len(service.get_facilities()),
        "facilities": service.get_facilities()
    }


@router.get("/summary/{facility_id}")
def get_facility_summary(facility_id: str):
    result = service.get_facility_summary(facility_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Facility not found"
        )

    return result


@router.get("/zone/{facility_id}/{zone_id}")
def get_zone_details(facility_id: str, zone_id: str):
    result = service.get_zone_details(facility_id, zone_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    return result


@router.get("/history/{facility_id}")
def get_occupancy_history(
    facility_id: str,
    zone_id: str = None,
    hours: int = Query(default=24, ge=1, le=2160)
):
    return {
        "facility_id": facility_id,
        "zone_id": zone_id,
        "hours": hours,
        "count": len(
            service.get_occupancy_history(
                facility_id,
                zone_id,
                hours
            )
        ),
        "readings": service.get_occupancy_history(
            facility_id,
            zone_id,
            hours
        )
    }


@router.get("/peak/{facility_id}")
def get_peak_occupancy(facility_id: str):
    return {
        "facility_id": facility_id,
        "peak_occupancy": service.get_peak_occupancy(
            facility_id
        )
    }


@router.get("/overcrowding/{facility_id}")
def get_overcrowding(
    facility_id: str,
    limit: int = Query(default=100, ge=1, le=1000)
):
    records = service.get_overcrowding_readings(
        facility_id,
        limit
    )

    return {
        "facility_id": facility_id,
        "count": len(records),
        "overcrowding_records": records
    }
