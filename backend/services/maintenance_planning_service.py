
from datetime import datetime, timedelta
from uuid import uuid4

from pymongo import MongoClient


class MaintenancePlanningService:

    def __init__(self):

        self.client = MongoClient(
            "mongodb://localhost:27017/",
            serverSelectionTimeoutMS=5000
        )

        self.db = self.client["facilityops"]

        self.assets = self.db["maintenance_assets"]
        self.readings = self.db["asset_sensor_readings"]
        self.schedules = self.db["maintenance_schedules"]
        self.alerts = self.db["maintenance_alerts"]
        self.work_orders = self.db["maintenance_work_orders"]

    # =================================================
    # HEALTH SCORE CALCULATION REUSE
    # =================================================

    def get_health_results(self):

        from services.maintenance_health_service import (
            MaintenanceHealthService
        )

        service = MaintenanceHealthService()

        try:
            return service.get_all_health()
        finally:
            service.close()

    # =================================================
    # ESTIMATE MAINTENANCE DATE
    # =================================================

    def estimate_days(self, status):

        if status == "Critical":
            return 1
        elif status == "Warning":
            return 7
        elif status == "Good":
            return 30
        else:
            return 90

    # =================================================
    # WORK ORDER RECOMMENDATION ENGINE
    # =================================================

    def recommend_tasks(self, issues):

        issue_text = " ".join(
            str(issue).lower() for issue in issues
        )

        tasks = []

        if "temperature" in issue_text or "heat" in issue_text:
            tasks.append("Inspect overheating and check cooling system")

        if "vibration" in issue_text:
            tasks.append("Inspect bearings, alignment and vibration levels")

        if "pressure" in issue_text:
            tasks.append("Inspect pressure system and check for leaks")

        if "runtime" in issue_text:
            tasks.append("Inspect equipment wear caused by extended runtime")

        if "sensor" in issue_text:
            tasks.append("Inspect sensor accuracy and connections")

        if not tasks:
            tasks.append("Perform general equipment inspection")

        return tasks

    # =================================================
    # GENERATE WORK ORDER RECOMMENDATIONS
    # =================================================

    def generate_work_orders(self, health_results):

        created = 0

        for item in health_results:

            status = item["status"]

            # Generate recommendations only for Warning/Critical
            if status not in ["Warning", "Critical"]:
                continue

            asset_id = item["asset_id"]
            issues = item.get("issues", [])
            tasks = self.recommend_tasks(issues)

            priority = (
                "Critical"
                if status == "Critical"
                else "High"
            )

            days = self.estimate_days(status)

            recommended_date = (
                datetime.utcnow() + timedelta(days=days)
            )

            work_order = {
                "work_order_id": f"WO-{uuid4().hex[:8].upper()}",
                "asset_id": asset_id,
                "asset_name": item["name"],
                "priority": priority,
                "health_score": item["health_score"],
                "issues": issues,
                "recommended_tasks": tasks,
                "description": "; ".join(tasks),
                "estimated_duration_hours": (
                    4 if status == "Critical" else 2
                ),
                "recommended_date": recommended_date,
                "work_order_status": "Pending",
                "generated_at": datetime.utcnow(),
                "data_source": "simulated",
            }

            # Update an existing pending recommendation
            # instead of creating duplicates on every refresh.
            existing = self.work_orders.find_one(
                {
                    "asset_id": asset_id,
                    "work_order_status": "Pending"
                }
            )

            if existing:

                self.work_orders.update_one(
                    {"work_order_id": existing["work_order_id"]},
                    {"$set": work_order}
                )

            else:

                self.work_orders.insert_one(work_order)

            created += 1

        return created

    # =================================================
    # REFRESH SCHEDULES, ALERTS AND WORK ORDERS
    # =================================================

    def generate_plans(self):

        health_results = self.get_health_results()

        schedules_created = 0
        alerts_created = 0

        for item in health_results:

            asset_id = item["asset_id"]
            score = item["health_score"]
            status = item["status"]
            issues = item["issues"]

            days = self.estimate_days(status)

            scheduled_date = (
                datetime.utcnow() + timedelta(days=days)
            )

            schedule = {
                "asset_id": asset_id,
                "asset_name": item["name"],
                "health_score": score,
                "status": status,
                "issues": issues,
                "maintenance_type": (
                    "Urgent Inspection"
                    if status == "Critical"
                    else "Preventive Inspection"
                ),
                "recommended_date": scheduled_date,
                "schedule_status": "Pending",
                "generated_at": datetime.utcnow(),
                "data_source": "simulated",
            }

            self.schedules.update_one(
                {"asset_id": asset_id},
                {"$set": schedule},
                upsert=True
            )

            schedules_created += 1

            # ALERT GENERATION

            if status in ["Warning", "Critical"]:

                severity = (
                    "Critical"
                    if status == "Critical"
                    else "Warning"
                )

                alert = {
                    "asset_id": asset_id,
                    "asset_name": item["name"],
                    "severity": severity,
                    "health_score": score,
                    "status": "Open",
                    "issues": issues,
                    "message": (
                        f"{item['name']} requires "
                        f"{'urgent' if severity == 'Critical' else 'preventive'} "
                        "inspection."
                    ),
                    "created_at": datetime.utcnow(),
                    "data_source": "simulated",
                }

                self.alerts.update_one(
                    {
                        "asset_id": asset_id,
                        "status": "Open"
                    },
                    {"$set": alert},
                    upsert=True
                )

                alerts_created += 1

            else:

                self.alerts.delete_many(
                    {
                        "asset_id": asset_id,
                        "status": "Open"
                    }
                )

        # WORK ORDER GENERATION
        work_orders_created = self.generate_work_orders(
            health_results
        )

        return {
            "assets_processed": len(health_results),
            "schedules_updated": schedules_created,
            "alerts_updated": alerts_created,
            "work_orders_generated": work_orders_created,
            "message": "Maintenance plans and work order recommendations refreshed"
        }

    # =================================================
    # GET SCHEDULES
    # =================================================

    def get_schedules(self):

        return list(
            self.schedules.find(
                {},
                {"_id": 0}
            ).sort("recommended_date", 1)
        )

    # =================================================
    # GET ALERTS
    # =================================================

    def get_alerts(self):

        return list(
            self.alerts.find(
                {},
                {"_id": 0}
            ).sort("created_at", -1)
        )
     # =================================================
    # CREATE MANUAL WORK ORDER
    # =================================================

    def create_work_order(self, asset_id):

        health_results = self.get_health_results()

        item = next(
            (x for x in health_results if x["asset_id"] == asset_id),
            None
        )

        if not item:
            return None

        issues = item.get("issues", [])
        tasks = self.recommend_tasks(issues)

        status = item["status"]
        priority = "Critical" if status == "Critical" else (
            "High" if status == "Warning" else "Medium"
        )

        work_order = {
            "work_order_id": f"WO-{uuid4().hex[:8].upper()}",
            "asset_id": item["asset_id"],
            "asset_name": item["name"],
            "priority": priority,
            "health_score": item["health_score"],
            "issues": issues,
            "recommended_tasks": tasks,
            "description": "; ".join(tasks),
            "estimated_duration_hours": 4 if status == "Critical" else 2,
            "recommended_date": datetime.utcnow() + timedelta(
                days=self.estimate_days(status)
            ),
            "work_order_status": "Pending",
            "generated_at": datetime.utcnow(),
            "data_source": "simulated",
        }

        self.work_orders.insert_one(work_order)

        return work_order
    
    # =================================================
    # GET WORK ORDERS
    # =================================================

    def get_work_orders(self):

        return list(
            self.work_orders.find(
                {},
                {"_id": 0}
            ).sort("recommended_date", 1)
        )

    # =================================================
    # CLOSE CONNECTION
    # =================================================

    def close(self):

        self.client.close()
