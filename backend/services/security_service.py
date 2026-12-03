
from datetime import datetime, timezone
import os

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING


load_dotenv()


class SecurityService:

    def __init__(self):
        mongo_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017/"
        )

        self.client = MongoClient(mongo_uri)
        self.db = self.client["facilityops"]

        self.events = self.db["security_events"]
        self.rules = self.db["security_rules"]
        self.alerts = self.db["security_alerts"]

        self._create_indexes()

    def _create_indexes(self):
        self.events.create_index(
            [("facility_id", ASCENDING), ("timestamp", DESCENDING)]
        )

        self.rules.create_index(
            [("event_type", ASCENDING), ("enabled", ASCENDING)]
        )

        self.alerts.create_index(
            [("alert_id", ASCENDING)],
            unique=True
        )

        self.alerts.create_index(
            [("facility_id", ASCENDING), ("created_at", DESCENDING)]
        )

        self.alerts.create_index(
            [("status", ASCENDING), ("severity", ASCENDING)]
        )

    @staticmethod
    def _serialize(document):
        if document is None:
            return None

        document["_id"] = str(document["_id"])
        return document

    # --------------------------------------------------
    # GENERATE SECURITY ALERTS
    # --------------------------------------------------

    def generate_alerts(self):
        """
        Match security events against enabled security rules.
        Create one alert per matching event and rule.
        Existing alerts are not duplicated.
        """

        enabled_rules = list(
            self.rules.find({"enabled": True})
        )

        rules_by_event_type = {}

        for rule in enabled_rules:
            event_type = rule.get("event_type")

            if event_type:
                rules_by_event_type.setdefault(
                    event_type, []
                ).append(rule)

        total_events = self.events.count_documents({})
        matched_events = 0
        alerts_created = 0
        existing_alerts = 0

        now = datetime.now(timezone.utc)

        for event in self.events.find({}):

            event_type = event.get("event_type")
            matching_rules = rules_by_event_type.get(
                event_type, []
            )

            if not matching_rules:
                continue

            matched_events += 1

            for rule in matching_rules:

                event_id = event.get("event_id")
                rule_id = rule.get("rule_id")

                if not event_id or not rule_id:
                    continue

                alert_id = f"SEC-ALERT-{event_id}-{rule_id}"

                alert_document = {
                    "alert_id": alert_id,
                    "event_id": event_id,
                    "facility_id": event.get("facility_id"),
                    "facility_name": event.get("facility_name"),
                    "zone_id": event.get("zone_id"),
                    "event_type": event_type,
                    "severity": rule.get(
                        "severity",
                        event.get("severity", "Medium")
                    ),
                    "event_description": event.get("description"),
                    "rule_id": rule_id,
                    "rule_name": rule.get("name"),
                    "recommended_action": rule.get(
                        "recommended_action"
                    ),
                    "event_timestamp": event.get("timestamp"),
                    "source": event.get("source"),
                    "evidence": event.get("evidence", {}),
                    "data_source": "simulated",
                }

                result = self.alerts.update_one(
                    {"alert_id": alert_id},
                    {
                        "$set": {
                            **alert_document,
                            "updated_at": now,
                        },
                        "$setOnInsert": {
                            "status": "New",
                            "created_at": now,
                        },
                    },
                    upsert=True
                )

                if result.upserted_id is not None:
                    alerts_created += 1
                else:
                    existing_alerts += 1

        total_alerts = self.alerts.count_documents({})

        return {
            "success": True,
            "message": "Security alert generation completed",
            "total_events": total_events,
            "enabled_rules": len(enabled_rules),
            "matched_events": matched_events,
            "alerts_created": alerts_created,
            "existing_alerts": existing_alerts,
            "total_alerts": total_alerts,
            "data_source": "simulated",
        }

    # --------------------------------------------------
    # SECURITY DASHBOARD SUMMARY
    # --------------------------------------------------

    def get_security_summary(self, facility_id=None):

        query = {}

        if facility_id:
            query["facility_id"] = facility_id

        total_alerts = self.alerts.count_documents(query)

        new_alerts = self.alerts.count_documents({
            **query,
            "status": "New"
        })

        acknowledged_alerts = self.alerts.count_documents({
            **query,
            "status": "Acknowledged"
        })

        critical_alerts = self.alerts.count_documents({
            **query,
            "severity": "Critical"
        })

        high_alerts = self.alerts.count_documents({
            **query,
            "severity": "High"
        })

        medium_alerts = self.alerts.count_documents({
            **query,
            "severity": "Medium"
        })

        low_alerts = self.alerts.count_documents({
            **query,
            "severity": "Low"
        })

        return {
            "facility_id": facility_id,
            "total_alerts": total_alerts,
            "new_alerts": new_alerts,
            "acknowledged_alerts": acknowledged_alerts,
            "critical_alerts": critical_alerts,
            "high_alerts": high_alerts,
            "medium_alerts": medium_alerts,
            "low_alerts": low_alerts,
            "data_source": "simulated",
        }

    # --------------------------------------------------
    # GET SECURITY ALERTS
    # --------------------------------------------------

    def get_alerts(
        self,
        facility_id=None,
        status=None,
        severity=None,
        limit=100
    ):

        query = {}

        if facility_id:
            query["facility_id"] = facility_id

        if status:
            query["status"] = status

        if severity:
            query["severity"] = severity

        documents = list(
            self.alerts.find(query)
            .sort("created_at", DESCENDING)
            .limit(limit)
        )

        return [
            self._serialize(document)
            for document in documents
        ]

    # --------------------------------------------------
    # GET SINGLE ALERT
    # --------------------------------------------------

    def get_alert_by_id(self, alert_id):

        document = self.alerts.find_one({
            "alert_id": alert_id
        })

        return self._serialize(document)

    # --------------------------------------------------
    # ACKNOWLEDGE ALERT
    # --------------------------------------------------

    def acknowledge_alert(self, alert_id):

        now = datetime.now(timezone.utc)

        result = self.alerts.update_one(
            {
                "alert_id": alert_id,
                "status": "New"
            },
            {
                "$set": {
                    "status": "Acknowledged",
                    "acknowledged_at": now,
                    "updated_at": now,
                }
            }
        )

        if result.matched_count == 0:
            existing = self.alerts.find_one({
                "alert_id": alert_id
            })

            if existing is None:
                return {
                    "success": False,
                    "message": "Alert not found",
                    "alert_id": alert_id,
                }

            return {
                "success": False,
                "message": "Alert is already acknowledged",
                "alert_id": alert_id,
                "status": existing.get("status"),
            }

        return {
            "success": True,
            "message": "Security alert acknowledged",
            "alert_id": alert_id,
            "status": "Acknowledged",
        }

    # --------------------------------------------------
    # GET SECURITY EVENTS
    # --------------------------------------------------

    def get_security_events(
        self,
        facility_id=None,
        event_type=None,
        severity=None,
        limit=100
    ):

        query = {}

        if facility_id:
            query["facility_id"] = facility_id

        if event_type:
            query["event_type"] = event_type

        if severity:
            query["severity"] = severity

        documents = list(
            self.events.find(query)
            .sort("timestamp", DESCENDING)
            .limit(limit)
        )

        return [
            self._serialize(document)
            for document in documents
        ]

    # --------------------------------------------------
    # CLOSE CONNECTION
    # --------------------------------------------------

    def close(self):
        self.client.close()
