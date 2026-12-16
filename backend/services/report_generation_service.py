import csv
import io
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from pymongo import MongoClient

from services.cost_optimization_service import CostOptimizationService
from services.facility_intelligence_service import FacilityIntelligenceService


class ReportGenerationService:
    def __init__(self):
        mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[os.getenv("MONGODB_DATABASE", "facilityops")]
        self.reports = self.db["facility_reports"]

    def close(self):
        self.client.close()

    def list_reports(self, facility_id: Optional[str] = None):
        query = {"facility_id": facility_id} if facility_id else {}
        docs = list(self.reports.find(query, {"_id": 0}).sort("created_at", -1).limit(100))
        return {"count": len(docs), "reports": docs}

    def generate(self, report_type: str, facility_id: str, start_period: Optional[str] = None, end_period: Optional[str] = None):
        cost = CostOptimizationService()
        intelligence = FacilityIntelligenceService()
        try:
            cost_summary = cost.summary(facility_id, start_period, end_period)
            breakdown = cost.breakdown(facility_id, start_period, end_period)
            recommendations = cost.recommendations_list(facility_id)
            latest_intelligence = intelligence.latest(facility_id) or {}
        finally:
            cost.close()
            intelligence.close()

        now = datetime.now(timezone.utc)
        report = {
            "report_id": f"RPT-{uuid.uuid4().hex[:12].upper()}",
            "report_type": report_type,
            "facility_id": facility_id,
            "reporting_period": {"start": start_period, "end": end_period},
            "created_at": now,
            "data_source": "mixed",
            "disclaimer": "Any simulated records are clearly labelled; verified facility bills should replace simulated cost data.",
            "facility_information": {"facility_id": facility_id},
            "operational_kpis": {
                "total_operational_cost": cost_summary["total_operational_cost"],
                "budget_utilization_percentage": cost_summary["budget_utilization_percentage"],
                "potential_monthly_savings": cost_summary["potential_monthly_savings"],
                "potential_annual_savings": cost_summary["potential_annual_savings"],
                "overall_facility_health": latest_intelligence.get("overall_facility_health"),
            },
            "cost_breakdown": breakdown,
            "budget_utilization": {
                "budget_total": cost_summary["budget_total"],
                "actual_cost": cost_summary["total_operational_cost"],
                "utilization_percentage": cost_summary["budget_utilization_percentage"],
            },
            "agent_insights": latest_intelligence.get("summary", {}),
            "anomalies_and_risks": {
                "agent_status": latest_intelligence.get("agent_status", {}),
                "security": latest_intelligence.get("summary", {}).get("security_risks"),
                "maintenance": latest_intelligence.get("summary", {}).get("maintenance_risks"),
            },
            "cost_savings_recommendations": recommendations["recommendations"],
        }
        self.reports.insert_one(report)
        return {k: v for k, v in report.items() if k != "_id"}

    def get_report(self, report_id: str):
        return self.reports.find_one({"report_id": report_id}, {"_id": 0})

    def csv_bytes(self, report_id: str):
        report = self.get_report(report_id)
        if not report:
            return None
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["FacilityOps Report", report["report_type"], report["facility_id"]])
        writer.writerow(["Report ID", report["report_id"]])
        writer.writerow(["Data source", report["data_source"]])
        writer.writerow([])
        writer.writerow(["Operational KPI", "Value"])
        for key, value in report["operational_kpis"].items():
            writer.writerow([key, value])
        writer.writerow([])
        writer.writerow(["Cost Savings Recommendation", "Category", "Priority", "Monthly Savings INR", "Annual Savings INR", "Status"])
        for item in report["cost_savings_recommendations"]:
            writer.writerow([
                item.get("recommended_action"),
                item.get("cost_category"),
                item.get("priority"),
                item.get("estimated_monthly_savings"),
                item.get("estimated_annual_savings"),
                item.get("status"),
            ])
        writer.writerow([])
        writer.writerow(["Disclaimer", report["disclaimer"]])
        return output.getvalue().encode("utf-8")

    def pdf_bytes(self, report_id: str):
        report = self.get_report(report_id)
        if not report:
            return None

        lines = [
            f"FacilityOps {report['report_type']}",
            f"Report ID: {report['report_id']}",
            f"Facility: {report['facility_id']}",
            f"Created: {report['created_at']}",
            f"Data source: {report['data_source']}",
            "",
            "Operational KPIs",
        ]
        for key, value in report["operational_kpis"].items():
            lines.append(f"{key}: {value}")
        lines.extend(["", "Agent Insights"])
        for key, value in report["agent_insights"].items():
            lines.append(f"{key}: {value}")
        lines.extend(["", "Cost-Saving Recommendations"])
        for item in report["cost_savings_recommendations"]:
            lines.append(
                f"- [{item.get('priority')}] {item.get('recommended_action')} "
                f"(monthly INR {item.get('estimated_monthly_savings')}, annual INR {item.get('estimated_annual_savings')})"
            )
        lines.extend(["", "Disclaimer", report["disclaimer"]])

        # Minimal standards-compliant PDF generated with the Python standard library.
        def pdf_escape(text):
            return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        stream = ["BT", "/F1 11 Tf", "50 790 Td", "14 TL"]
        for index, line in enumerate(lines[:55]):
            if index:
                stream.append("T*")
            stream.append(f"({pdf_escape(str(line)[:110])}) Tj")
        stream.append("ET")
        content = "\n".join(stream).encode("latin-1", "replace")

        objects = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream",
        ]
        pdf = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for number, obj in enumerate(objects, 1):
            offsets.append(len(pdf))
            pdf.extend(f"{number} 0 obj\n".encode("ascii"))
            pdf.extend(obj)
            pdf.extend(b"\nendobj\n")
        xref = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        pdf.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
        )
        return bytes(pdf)
