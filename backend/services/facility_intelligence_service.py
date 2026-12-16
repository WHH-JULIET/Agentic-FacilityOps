import os
import uuid
from datetime import datetime, timezone

from pymongo import MongoClient, DESCENDING

from services.cost_optimization_service import CostOptimizationService
from services.occupancy_service import OccupancyService
from services.security_service import SecurityService
from services.maintenance_health_service import MaintenanceHealthService


class FacilityIntelligenceService:
    def __init__(self):
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[os.getenv("MONGODB_DATABASE", "facilityops")]
        self.history = self.db["facility_intelligence_runs"]

    def close(self):
        self.client.close()

    def analyze(self, facility_id: str = "FAC-001"):
        now = datetime.now(timezone.utc)
        statuses = {}
        agent_outputs = {}

        try:
            occupancy = OccupancyService()
            summary = occupancy.get_facility_summary(facility_id)
            agent_outputs["occupancy"] = summary
            statuses["occupancy"] = "completed"
        except Exception as error:
            statuses["occupancy"] = "failed"
            agent_outputs["occupancy"] = {"error": str(error)}

        try:
            security = SecurityService()
            security_summary = security.get_security_summary(facility_id)
            security_alerts = security.get_alerts(facility_id=facility_id, limit=100)
            agent_outputs["security"] = {"summary": security_summary, "alerts": security_alerts}
            statuses["security"] = "completed"
            security.close()
        except Exception as error:
            statuses["security"] = "failed"
            agent_outputs["security"] = {"error": str(error)}

        try:
            maintenance = MaintenanceHealthService()
            all_health = maintenance.get_all_health()
            agent_outputs["maintenance"] = {"assets": all_health}
            statuses["maintenance"] = "completed"
            maintenance.close()
        except Exception as error:
            statuses["maintenance"] = "failed"
            agent_outputs["maintenance"] = {"error": str(error)}

        try:
            cost = CostOptimizationService()
            cost_result = cost.analyze(facility_id)
            cost_summary = cost.summary(facility_id)
            agent_outputs["cost"] = {"analysis": cost_result, "summary": cost_summary}
            statuses["cost"] = "completed"
            cost.close()
        except Exception as error:
            statuses["cost"] = "failed"
            agent_outputs["cost"] = {"error": str(error)}

        agent_outputs["energy"] = {
            "status": "unavailable",
            "message": "No facility-level energy billing dataset is connected; grid telemetry is not facility expenditure.",
        }
        statuses["energy"] = "unavailable"

        occupancy_utilization = agent_outputs.get("occupancy", {}).get("overall_utilization_percentage", 0)
        security_summary = agent_outputs.get("security", {}).get("summary", {})
        maintenance_assets = agent_outputs.get("maintenance", {}).get("assets", [])
        critical_assets = sum(1 for asset in maintenance_assets if str(asset.get("status", "")).lower() == "critical")
        warning_assets = sum(1 for asset in maintenance_assets if str(asset.get("status", "")).lower() in ("warning", "critical"))
        cost_summary = agent_outputs.get("cost", {}).get("summary", {})
        security_alerts = security_summary.get("new_alerts", security_summary.get("critical_alerts", 0))

        health_score = 100
        health_score -= max(0, critical_assets * 8)
        health_score -= max(0, warning_assets * 3)
        health_score -= min(20, int(security_summary.get("critical_alerts", 0)) * 5)
        health_score -= min(10, int(security_summary.get("high_alerts", 0)))
        if occupancy_utilization < 40:
            health_score -= 8
        health_score = max(0, min(100, health_score))

        result = {
            "run_id": f"FI-{uuid.uuid4().hex[:12]}",
            "facility_id": facility_id,
            "timestamp": now,
            "status": "completed",
            "agent_status": statuses,
            "overall_facility_health": health_score,
            "summary": {
                "energy": "Facility-level energy expenditure unavailable; no grid-level dataset was used as a building bill.",
                "maintenance_risks": f"{critical_assets} critical and {warning_assets} warning/critical assets require attention.",
                "occupancy": f"Average utilization is {round(float(occupancy_utilization), 2)}%.",
                "security_risks": f"{security_alerts} new security alerts require review.",
                "cost_savings": f"Potential monthly savings: INR {cost_summary.get('potential_monthly_savings', 0):,.2f}.",
            },
            "agent_outputs": agent_outputs,
            "data_source": "mixed",
            "disclaimer": "Occupancy, security, maintenance, and costs may use simulated data. Estimates are not verified operational savings.",
        }
        self.history.insert_one(result)
        return {k: v for k, v in result.items() if k != "_id"}

    def latest(self, facility_id: str = None):
        query = {"facility_id": facility_id} if facility_id else {}
        result = self.history.find_one(query, {"_id": 0}, sort=[("timestamp", DESCENDING)])
        return result

    def history_list(self, facility_id: str = None, limit: int = 50):
        query = {"facility_id": facility_id} if facility_id else {}
        docs = list(self.history.find(query, {"_id": 0}).sort("timestamp", DESCENDING).limit(limit))
        return {"count": len(docs), "history": docs}

    def health(self, facility_id: str = None):
        return self.latest(facility_id) or {"facility_id": facility_id, "overall_facility_health": None, "status": "no_analysis"}
