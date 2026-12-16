
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class EnergyDataService:

    def __init__(self):
        mongo_url = (
            os.getenv("MONGODB_URI")
            or os.getenv("MONGO_URL")
            or "mongodb://127.0.0.1:27017/"
        )

        self.client = MongoClient(
            mongo_url,
            serverSelectionTimeoutMS=5000
        )

        self.db = self.client["facilityops"]

        self.readings = self.db["energy_readings"]
        self.anomalies = self.db["energy_anomalies"]
        self.events = self.db["anomaly_events"]

    def close(self):
        self.client.close()

    def check_connection(self):
        self.client.admin.command("ping")
        return True

    def count_readings(self, start_date=None, end_date=None):
     filters = self.build_date_filter(start_date, end_date)
     return self.readings.count_documents(filters)


    def count_anomalies(self, start_date=None, end_date=None):
        filters = self.build_date_filter(start_date, end_date)
        return self.anomalies.count_documents(filters)


    def count_events(self):
        return self.events.count_documents({})


    @staticmethod
    def serialize(document):
        if document is None:
            return None

        document.pop("_id", None)

        for key, value in document.items():
            if isinstance(value, datetime):
                document[key] = value.isoformat()

        return document

    @staticmethod
    def build_date_filter(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ):
        filters = {}

        start = (
            datetime.fromisoformat(start_date)
            if start_date else None
        )

        end = (
            datetime.fromisoformat(end_date)
            if end_date else None
        )

        if start and end and start > end:
            raise ValueError(
                "Start date must be before end date."
            )

        if start or end:
            filters["Timestamp"] = {}

            if start:
                filters["Timestamp"]["$gte"] = start

            if end:
                filters["Timestamp"]["$lte"] = end

        return filters

    
    def get_readings(
        self,
        start_date=None,
        end_date=None,
        limit=100
    ):
        filters = self.build_date_filter(
        start_date,
        end_date
    )

        cursor = (
            self.readings.find(
                filters,
                {"_id": 0}
            )
            .sort("Timestamp", DESCENDING)
        )

    # None means retrieve all matching records.
        if limit is not None:
            cursor = cursor.limit(limit)

        records = list(cursor)

        return [
            self.serialize(record)
            for record in records
        ]


    def get_anomalies(
        self,
        start_date=None,
        end_date=None,
        limit=100
    ):
        filters = self.build_date_filter(
            start_date,
            end_date
        )

        cursor = (
        self.anomalies.find(
            filters,
            {"_id": 0}
        )
        .sort("Timestamp", DESCENDING)
    )

    # None means retrieve all matching anomaly records.
        if limit is not None:
            cursor = cursor.limit(limit)

        records = list(cursor)

        return [
            self.serialize(record)
            for record in records
        ]

    def get_significant_anomalies(self, limit=20):
        """Return the largest anomaly scores, not simply the most recent flags."""
        records = list(
            self.anomalies.find({}, {"_id": 0})
            .sort("Anomaly_Score", DESCENDING)
            .limit(limit)
        )
        return [self.serialize(record) for record in records]

    def get_latest_reading(self):
        record = self.readings.find_one(
            {},
            {"_id": 0},
            sort=[("Timestamp", DESCENDING)]
        )
        return self.serialize(record)

    def get_events(self, limit=100):

        records = list(
            self.events.find(
                {},
                {"_id": 0}
            )
            .sort("Start_Time", DESCENDING)
            .limit(limit)
        )

        return [
            self.serialize(record)
            for record in records
        ]

    def get_peak_demand(self):

        record = self.readings.find_one(
            {},
            {"_id": 0},
            sort=[("Demand (MW)", DESCENDING)]
        )

        return self.serialize(record)

    def get_high_demand_readings(self, limit=20):
        """
        Identify readings at or above the
        95th percentile of recorded demand.
        """

        demand_values = list(
            self.readings.find(
                {},
                {
                    "_id": 0,
                    "Demand (MW)": 1
                }
            )
        )

        values = sorted(
            item["Demand (MW)"]
            for item in demand_values
            if item.get("Demand (MW)") is not None
        )

        if not values:
            return {
                "threshold_mw": None,
                "readings": []
            }

        index = int(0.95 * (len(values) - 1))
        threshold = values[index]

        records = list(
            self.readings.find(
                {
                    "Demand (MW)": {
                        "$gte": threshold
                    }
                },
                {"_id": 0}
            )
            .sort("Demand (MW)", DESCENDING)
            .limit(limit)
        )

        return {
            "threshold_mw": threshold,
            "readings": [
                self.serialize(record)
                for record in records
            ]
        }
