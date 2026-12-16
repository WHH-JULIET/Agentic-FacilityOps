import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from pymongo import MongoClient, DESCENDING
from dotenv import load_dotenv


load_dotenv()


class CostOptimizationService:
    def __init__(self):
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[os.getenv("MONGODB_DATABASE", "facilityops")]
        self.records = self.db["facility_cost_records"]
        self.budgets = self.db["facility_budgets"]
        self.recommendations = self.db["cost_recommendations"]
        self.runs = self.db["cost_optimization_runs"]
        self.occupancy = self.db["occupancy_readings"]
        self.occupancy_facilities = self.db["occupancy_facilities"]
        self.security_alerts = self.db["security_alerts"]
        self.maintenance_schedules = self.db["maintenance_schedules"]
        self._ensure_seeded()

    def close(self):
        self.client.close()

    def _ensure_seeded(self):
        now = datetime.now(timezone.utc)
        facilities = list(self.occupancy_facilities.find({}, {"_id": 0, "facility_id": 1, "facility_name": 1}))
        if not facilities:
            facilities = [
                {"facility_id": "FAC-001", "facility_name": "City General Hospital"},
                {"facility_id": "FAC-002", "facility_name": "Infy Tech Park"},
            ]

        for index, facility in enumerate(facilities):
            facility_id = facility["facility_id"]
            if self.records.count_documents({"facility_id": facility_id}) == 0:
                category_base = {
                    "Energy": 410000 + index * 70000,
                    "Maintenance": 210000 + index * 40000,
                    "Security": 95000 + index * 15000,
                    "Occupancy": 65000 + index * 12000,
                    "Facility": 120000 + index * 22000,
                }
                for month_offset in range(6):
                    period = now.replace(day=1) - __import__("datetime").timedelta(days=30 * month_offset)
                    period_key = period.strftime("%Y-%m")
                    for category, base in category_base.items():
                        amount = round(base * (1 + (month_offset % 3) * 0.012), 2)
                        self.records.insert_one({
                            "record_id": f"COST-{facility_id}-{period_key}-{category.upper()}",
                            "facility_id": facility_id,
                            "facility_name": facility.get("facility_name"),
                            "period": period_key,
                            "cost_category": category,
                            "amount_inr": amount,
                            "data_source": "simulated",
                            "assumptions": "Realistic simulated facility expenditure; replace with verified billing data.",
                            "created_at": now,
                        })

            if self.budgets.count_documents({"facility_id": facility_id}) == 0:
                self.budgets.insert_one({
                    "facility_id": facility_id,
                    "period": now.strftime("%Y-%m"),
                    "annual_budget_inr": 12000000 + index * 1800000,
                    "monthly_budget_inr": 1000000 + index * 150000,
                    "data_source": "simulated",
                    "assumptions": "Simulated facility budget for dashboard and budget-compliance demonstrations.",
                    "created_at": now,
                })

    def facilities(self):
        return list(self.occupancy_facilities.find({}, {"_id": 0, "facility_id": 1, "facility_name": 1}))

    def summary(self, facility_id: Optional[str] = None, start_period: Optional[str] = None, end_period: Optional[str] = None):
        query = {}
        if facility_id:
            query["facility_id"] = facility_id
        if start_period or end_period:
            query["period"] = {}
            if start_period:
                query["period"]["$gte"] = start_period
            if end_period:
                query["period"]["$lte"] = end_period
        elif facility_id:
            latest_record = self.records.find_one({"facility_id": facility_id}, {"period": 1, "_id": 0}, sort=[("period", DESCENDING)])
            if latest_record:
                query["period"] = latest_record["period"]
        else:
            latest_record = self.records.find_one({}, {"period": 1, "_id": 0}, sort=[("period", DESCENDING)])
            if latest_record:
                query["period"] = latest_record["period"]

        records = list(self.records.find(query, {"_id": 0}).sort("period", DESCENDING))
        total = sum(float(r.get("amount_inr", 0)) for r in records)
        category_totals = {}
        for record in records:
            category = record.get("cost_category", "Other")
            category_totals[category] = round(category_totals.get(category, 0) + float(record.get("amount_inr", 0)), 2)

        budget_query = {}
        if facility_id:
            budget_query["facility_id"] = facility_id
        budgets = list(self.budgets.find(budget_query, {"_id": 0}))
        budget_total = sum(float(b.get("monthly_budget_inr", 0)) for b in budgets)
        utilization = round((total / budget_total * 100), 2) if budget_total else 0

        rec_query = dict(query)
        rec_query.pop("period", None)
        recommendation_docs = list(self.recommendations.find(rec_query, {"_id": 0}).sort("timestamp", DESCENDING))
        unique_recommendations = {}
        for recommendation in recommendation_docs:
            key = (recommendation.get("facility_id"), recommendation.get("cost_category"))
            if key not in unique_recommendations:
                unique_recommendations[key] = recommendation
        potential_savings = sum(
            float(r.get("estimated_monthly_savings", 0))
            for r in unique_recommendations.values()
        )

        return {
            "facility_id": facility_id,
            "reporting_period": {"start": start_period, "end": end_period},
            "total_operational_cost": round(total, 2),
            "potential_monthly_savings": round(potential_savings, 2),
            "potential_annual_savings": round(potential_savings * 12, 2),
            "budget_total": round(budget_total, 2),
            "budget_utilization_percentage": utilization,
            "category_totals": category_totals,
            "data_source": "simulated",
            "disclaimer": "Cost records and budgets are simulated unless facility billing data is imported.",
        }

    def breakdown(self, facility_id: Optional[str] = None, start_period: Optional[str] = None, end_period: Optional[str] = None):
        summary = self.summary(facility_id, start_period, end_period)
        query = {}
        if facility_id:
            query["facility_id"] = facility_id
        if start_period or end_period:
            query["period"] = {}
            if start_period:
                query["period"]["$gte"] = start_period
            if end_period:
                query["period"]["$lte"] = end_period

        monthly = {}
        for record in self.records.find(query, {"_id": 0}):
            period = record["period"]
            monthly.setdefault(period, 0)
            monthly[period] += float(record["amount_inr"])

        facility_totals = {}
        for record in self.records.find(query, {"_id": 0}):
            facility_totals.setdefault(record["facility_id"], 0)
            facility_totals[record["facility_id"]] += float(record["amount_inr"])

        return {
            "category": [{"category": k, "amount": v} for k, v in summary["category_totals"].items()],
            "monthly": [{"period": k, "amount": round(v, 2)} for k, v in sorted(monthly.items())],
            "facility": [{"facility_id": k, "amount": round(v, 2)} for k, v in sorted(facility_totals.items())],
            "data_source": "simulated",
        }

    def analyze(self, facility_id: Optional[str] = None):
        now = datetime.now(timezone.utc)
        targets = [facility_id] if facility_id else [f["facility_id"] for f in self.facilities()]
        created = []
        for target in targets:
            latest_records = list(self.records.find({"facility_id": target}, {"_id": 0}).sort("period", DESCENDING).limit(100))
            category_amount = {}
            for record in latest_records:
                category = record["cost_category"]
                category_amount[category] = category_amount.get(category, 0) + float(record["amount_inr"])

            occupancy_utilization = 0
            occupancy_records = list(self.occupancy.find({"facility_id": target}, {"utilization_percentage": 1, "_id": 0}).sort("timestamp", DESCENDING).limit(100))
            if occupancy_records:
                occupancy_utilization = sum(float(r.get("utilization_percentage", 0)) for r in occupancy_records) / len(occupancy_records)

            security_count = self.security_alerts.count_documents({"facility_id": target, "status": "New"})
            maintenance_count = self.maintenance_schedules.count_documents({"facility_id": target, "status": {"$in": ["Warning", "Critical"]}})

            proposals = [
                ("Energy", "HVAC and lighting schedules may overlap low-utilization periods.", "Optimize schedules and setback temperatures during low-occupancy periods.", 0.08, 50000),
                ("Maintenance", "Reactive maintenance cost exposure may be elevated.", "Prioritize preventive maintenance for Warning/Critical assets.", 0.06, 35000),
                ("Security", "Security alert volume may increase monitoring workload.", "Triage repeated alerts and tune rules to reduce false positives.", 0.04, 25000),
                ("Occupancy", "Low average utilization indicates possible resource under-use.", "Shift shared-space schedules and consolidate low-use zones.", 0.10, 30000),
            ]
            for category, problem, action, savings_rate, implementation_cost in proposals:
                base = category_amount.get(category, 0)
                if base <= 0:
                    continue
                monthly_savings = round(base / max(len(set(r["period"] for r in latest_records)), 1) * savings_rate, 2)
                annual_savings = round(monthly_savings * 12, 2)
                roi = round(((annual_savings - implementation_cost) / implementation_cost * 100), 2) if implementation_cost else None
                evidence = {
                    "latest_category_cost_inr": round(base, 2),
                    "occupancy_utilization_percentage": round(occupancy_utilization, 2),
                    "new_security_alerts": security_count,
                    "warning_or_critical_maintenance_schedules": maintenance_count,
                }
                if category == "Occupancy" and occupancy_utilization >= 45:
                    continue
                recommendation = {
                    "recommendation_id": f"COST-{target}-{category.upper()}-{uuid.uuid4().hex[:8]}",
                    "facility_id": target,
                    "cost_category": category,
                    "problem_identified": problem,
                    "supporting_evidence": evidence,
                    "recommended_action": action,
                    "estimated_monthly_savings": monthly_savings,
                    "estimated_annual_savings": annual_savings,
                    "implementation_cost": implementation_cost,
                    "estimated_roi_percentage": roi,
                    "priority": "High" if monthly_savings >= 30000 else "Medium",
                    "status": "Open",
                    "timestamp": now,
                    "data_source": "simulated",
                    "assumption": "Savings are estimates derived from simulated cost allocation and configurable scenario rates; not verified savings.",
                }
                existing = self.recommendations.find_one({"facility_id": target, "cost_category": category}, {"_id": 0})
                if existing:
                    recommendation["recommendation_id"] = existing["recommendation_id"]
                    recommendation["status"] = existing.get("status", "Open")
                self.recommendations.update_one(
                    {"facility_id": target, "cost_category": category},
                    {"$set": recommendation, "$setOnInsert": {"created_at": now}},
                    upsert=True,
                )
                created.append({k: v for k, v in recommendation.items() if k != "_id"})

        run = {
            "run_id": f"COR-{uuid.uuid4().hex[:12]}",
            "facility_id": facility_id,
            "status": "completed",
            "recommendations_created": len(created),
            "timestamp": now,
            "data_source": "simulated",
        }
        self.runs.insert_one(run)
        return {"success": True, "run": {k: v for k, v in run.items() if k != "_id"}, "recommendations": created}

    def recommendations_list(self, facility_id: Optional[str] = None, status: Optional[str] = None):
        query = {}
        if facility_id:
            query["facility_id"] = facility_id
        if status:
            query["status"] = status
        docs = list(self.recommendations.find(query, {"_id": 0}).sort("timestamp", DESCENDING))
        unique = {}
        for document in docs:
            key = (document.get("facility_id"), document.get("cost_category"))
            if key not in unique:
                unique[key] = document
        recommendations = list(unique.values())
        return {"count": len(recommendations), "recommendations": recommendations}

    def update_recommendation(self, recommendation_id: str, status: str):
        result = self.recommendations.update_one(
            {"recommendation_id": recommendation_id},
            {"$set": {"status": status, "updated_at": datetime.now(timezone.utc)}},
        )
        if not result.matched_count:
            return None
        return self.recommendations.find_one({"recommendation_id": recommendation_id}, {"_id": 0})

    def budget(self, facility_id: Optional[str] = None):
        query = {"facility_id": facility_id} if facility_id else {}
        budgets = list(self.budgets.find(query, {"_id": 0}))
        for budget in budgets:
            actual_records = list(self.records.find({"facility_id": budget["facility_id"], "period": budget["period"]}, {"_id": 0}))
            actual = sum(float(r["amount_inr"]) for r in actual_records)
            budget["actual_month_inr"] = round(actual, 2)
            budget["variance_inr"] = round(actual - float(budget["monthly_budget_inr"]), 2)
            budget["utilization_percentage"] = round(actual / float(budget["monthly_budget_inr"]) * 100, 2) if budget["monthly_budget_inr"] else 0
        return {"count": len(budgets), "budgets": budgets}
