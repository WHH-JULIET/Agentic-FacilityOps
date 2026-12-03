
from datetime import datetime, timedelta

from pymongo import MongoClient, DESCENDING
import os


class OccupancyService:

    def __init__(self):
        mongo_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017/"
        )

        self.client = MongoClient(mongo_uri)
        self.db = self.client["facilityops"]

        self.facilities = self.db["occupancy_facilities"]
        self.zones = self.db["occupancy_zones"]
        self.readings = self.db["occupancy_readings"]

    # -------------------------------------------------
    # FACILITY LIST
    # -------------------------------------------------

    def get_facilities(self):
        return list(
            self.facilities.find({}, {"_id": 0})
        )

    # -------------------------------------------------
    # FACILITY OCCUPANCY SUMMARY
    # -------------------------------------------------

    def get_facility_summary(self, facility_id):

        facility = self.facilities.find_one(
            {"facility_id": facility_id},
            {"_id": 0}
        )

        if not facility:
            return None

        zones = list(
            self.zones.find(
                {"facility_id": facility_id},
                {"_id": 0}
            )
        )

        zone_summaries = []

        for zone in zones:

            latest = self.readings.find_one(
                {
                    "facility_id": facility_id,
                    "zone_id": zone["zone_id"]
                },
                sort=[("timestamp", DESCENDING)]
            )

            if latest:
                zone_summaries.append({
                    "zone_id": zone["zone_id"],
                    "zone_name": zone["zone_name"],
                    "zone_type": zone["zone_type"],
                    "capacity": latest["capacity"],
                    "occupancy_count": latest["occupancy_count"],
                    "utilization_percentage": latest[
                        "utilization_percentage"
                    ],
                    "is_overcrowded": latest["is_overcrowded"],
                    "timestamp": latest["timestamp"]
                })

        total_capacity = sum(
            item["capacity"] for item in zone_summaries
        )

        total_occupancy = sum(
            item["occupancy_count"] for item in zone_summaries
        )

        utilization = (
            round((total_occupancy / total_capacity) * 100, 2)
            if total_capacity > 0 else 0
        )

        return {
            "facility": facility,
            "total_zones": len(zones),
            "total_capacity": total_capacity,
            "total_occupancy": total_occupancy,
            "overall_utilization_percentage": utilization,
            "overcrowded_zones": sum(
                1 for item in zone_summaries
                if item["is_overcrowded"]
            ),
            "zones": zone_summaries,
            "data_source": "simulated"
        }

    # -------------------------------------------------
    # ZONE DETAILS
    # -------------------------------------------------

    def get_zone_details(self, facility_id, zone_id):

        zone = self.zones.find_one(
            {
                "facility_id": facility_id,
                "zone_id": zone_id
            },
            {"_id": 0}
        )

        if not zone:
            return None

        latest = self.readings.find_one(
            {
                "facility_id": facility_id,
                "zone_id": zone_id
            },
            sort=[("timestamp", DESCENDING)]
        )

        if not latest:
            return None

        return {
            "zone": zone,
            "latest_reading": {
                "occupancy_count": latest["occupancy_count"],
                "capacity": latest["capacity"],
                "utilization_percentage": latest[
                    "utilization_percentage"
                ],
                "is_overcrowded": latest["is_overcrowded"],
                "timestamp": latest["timestamp"]
            },
            "data_source": "simulated"
        }

    # -------------------------------------------------
    # OCCUPANCY HISTORY
    # -------------------------------------------------

    def get_occupancy_history(
        self,
        facility_id,
        zone_id=None,
        hours=24
    ):

        start_time = datetime.now() - timedelta(hours=hours)

        query = {
            "facility_id": facility_id,
            "timestamp": {"$gte": start_time}
        }

        if zone_id:
            query["zone_id"] = zone_id

        readings = list(
            self.readings.find(
                query,
                {"_id": 0}
            ).sort("timestamp", 1)
        )

        return readings

    # -------------------------------------------------
    # PEAK OCCUPANCY
    # -------------------------------------------------

    def get_peak_occupancy(self, facility_id):

        pipeline = [
            {"$match": {"facility_id": facility_id}},
            {
                "$group": {
                    "_id": "$zone_id",
                    "zone_name": {"$first": "$zone_name"},
                    "peak_occupancy": {
                        "$max": "$occupancy_count"
                    },
                    "peak_utilization": {
                        "$max": "$utilization_percentage"
                    }
                }
            },
            {"$sort": {"peak_utilization": -1}}
        ]

        return list(
            self.readings.aggregate(pipeline)
        )

    # -------------------------------------------------
    # OVERCROWDING HISTORY
    # -------------------------------------------------

    def get_overcrowding_readings(
        self,
        facility_id,
        limit=100
    ):

        return list(
            self.readings.find(
                {
                    "facility_id": facility_id,
                    "is_overcrowded": True
                },
                {"_id": 0}
            )
            .sort("timestamp", DESCENDING)
            .limit(limit)
        )
