
from datetime import datetime, timedelta
from typing import Any
from unittest import result

from services.energy_data_service import EnergyDataService


class EnergyRecommendationService:
    """
    Generates evidence-based energy recommendations using
    readings, anomaly flags and events stored in MongoDB.

    Dataset scope: India-level electricity grid data.
    These are analytical recommendations, not building-level
    equipment control instructions.
    """

    def __init__(self):
        self.data_service = EnergyDataService()

    @staticmethod
    def _number(value: Any, default: float = 0.0) -> float:
        try:
            result = float(value)
            if result != result:  # NaN check
                return default
            return result
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _timestamp(reading: dict) -> str:
        return str(reading.get("Timestamp", "Unknown"))

    def _get_readings(self, limit=None) -> list:
        result = self.data_service.get_readings(
            limit=limit
    )

        return result or []

    def _get_anomalies(self, limit=None) -> list:
        result = self.data_service.get_anomalies(
            limit=limit
    )

        return result or []

    def _high_demand_recommendation(
        self,
        readings: list
    ) -> list:

        if not readings:
            return []

        demands = [
            self._number(row.get("Demand (MW)"))
            for row in readings
            if row.get("Demand (MW)") is not None
        ]

        if not demands:
            return []

        sorted_demands = sorted(demands)
        percentile_index = min(
            int(0.95 * (len(sorted_demands) - 1)),
            len(sorted_demands) - 1
        )

        threshold = sorted_demands[percentile_index]

        high_demand_readings = [
            row for row in readings
            if self._number(row.get("Demand (MW)")) >= threshold
        ]

        if not high_demand_readings:
            return []

        peak = max(
            high_demand_readings,
            key=lambda row: self._number(row.get("Demand (MW)"))
        )

        peak_value = self._number(peak.get("Demand (MW)"))

        return [{
            "id": "REC-HIGH-001",
            "category": "high_demand",
            "priority": "high",
            "title": "Investigate high-demand periods",
            "description": (
                "Review periods where electricity demand reaches "
                "or exceeds the historical 95th-percentile threshold. "
                "Investigate demand drivers and evaluate demand-response "
                "or load-shifting opportunities."
            ),
            "suggested_actions": [
                "Identify the hours with the highest electricity demand.",
                "Investigate demand drivers during those hours.",
                "Evaluate whether flexible demand can be shifted to lower-demand periods.",
                "Monitor future readings to assess whether demand peaks change."
            ],
            "evidence": {
                "threshold_mw": round(threshold, 2),
                "high_demand_readings": len(high_demand_readings),
                "peak_demand_mw": round(peak_value, 2),
                "peak_timestamp": self._timestamp(peak)
            }
        }]

    def _renewable_recommendation(
        self,
        readings: list
    ) -> list:

        valid_rows = []

        for row in readings:
            demand = self._number(row.get("Demand (MW)"))
            solar = self._number(row.get("Solar (MW)"))
            wind = self._number(row.get("Wind (MW)"))

            # Exclude invalid negative renewable readings.
            if demand > 0 and solar >= 0 and wind >= 0:
                valid_rows.append({
                    "demand": demand,
                    "solar": solar,
                    "wind": wind,
                    "timestamp": self._timestamp(row)
                })

        if not valid_rows:
            return []

        contributions = [
            ((row["solar"] + row["wind"]) / row["demand"]) * 100
            for row in valid_rows
        ]

        average_contribution = (
            sum(contributions) / len(contributions)
        )

        lowest_index = contributions.index(min(contributions))
        lowest_row = valid_rows[lowest_index]

        return [{
            "id": "REC-RENEWABLE-001",
            "category": "renewable_utilization",
            "priority": "medium",
            "title": "Review renewable generation contribution",
            "description": (
                "Evaluate periods with relatively low combined solar "
                "and wind generation compared with electricity demand. "
                "Review renewable availability, generation variability "
                "and opportunities for better renewable integration."
            ),
            "suggested_actions": [
                "Compare solar and wind generation patterns across hours.",
                "Identify periods with relatively low renewable contribution.",
                "Evaluate renewable forecasting and grid balancing opportunities.",
                "Assess storage and flexible demand options where technically feasible."
            ],
            "evidence": {
                "average_renewable_contribution_percent": round(
                    average_contribution, 2
                ),
                "lowest_contribution_percent": round(
                    min(contributions), 2
                ),
                "lowest_contribution_timestamp": lowest_row["timestamp"],
                "valid_readings_analyzed": len(valid_rows)
            }
        }]

    def _anomaly_recommendations(
        self,
        anomalies: list
    ) -> list:

        if not anomalies:
            return []

        return [{
            "id": "REC-ANOMALY-001",
            "category": "anomaly_investigation",
            "priority": "high",
            "title": "Investigate unusual energy readings",
            "description": (
                "The anomaly detection system has identified unusual "
                "energy readings. Review the flagged periods and compare "
                "them with demand, solar, wind and generation data. "
                "An anomaly flag does not confirm an equipment fault."
            ),
            "suggested_actions": [
                "Review the timestamps of flagged readings.",
                "Compare unusual values with surrounding readings.",
                "Check for possible data-quality issues.",
                "Investigate operational explanations before taking action."
            ],
            "evidence": {
                "anomaly_records_analyzed": len(anomalies),
                "sample_timestamps": [
                    self._timestamp(row)
                    for row in anomalies[:5]
                ]
            }
        }]

    def _solar_data_quality_recommendation(
        self,
        readings: list
    ) -> list:

        negative_solar = [
            row for row in readings
            if row.get("Solar (MW)") is not None
            and self._number(row.get("Solar (MW)")) < 0
        ]

        if not negative_solar:
            return []

        return [{
            "id": "REC-DATA-QUALITY-001",
            "category": "data_quality",
            "priority": "medium",
            "title": "Review negative solar generation readings",
            "description": (
                "Negative solar generation values were found in the "
                "dataset. Verify source definitions, measurement "
                "conventions and data processing before using these "
                "values in operational decisions."
            ),
            "suggested_actions": [
                "Verify negative readings against the original source files.",
                "Check measurement conventions and data processing.",
                "Preserve original values for auditability.",
                "Exclude invalid values from calculations where appropriate."
            ],
            "evidence": {
                "negative_solar_readings": len(negative_solar),
                "minimum_solar_mw": round(
                    min(
                        self._number(row.get("Solar (MW)"))
                        for row in negative_solar
                    ),
                    2
                ),
                "sample_timestamps": [
                    self._timestamp(row)
                    for row in negative_solar[:5]
                ]
            }
        }]

    def generate_recommendations(self) -> dict:
        """
        Generate all available recommendations from MongoDB data.
        """

        readings = self._get_readings(limit=None)
        anomalies = self._get_anomalies(limit=None)

        recommendations = []

        recommendations.extend(
            self._high_demand_recommendation(readings)
        )

        recommendations.extend(
            self._renewable_recommendation(readings)
        )

        recommendations.extend(
            self._anomaly_recommendations(anomalies)
        )

        recommendations.extend(
            self._solar_data_quality_recommendation(readings)
        )

        return {
            "generated_at": datetime.now().isoformat(),
            "dataset_scope": "India-level electricity grid",
            "readings_analyzed": len(readings),
            "anomalies_analyzed": len(anomalies),
            "total": len(recommendations),
            "recommendations": recommendations
        }
