
import logging
import math
from typing import Any

from services.gemini_service import GeminiService
from services.energy_data_service import EnergyDataService


data_service = EnergyDataService()
_gemini_service = None
logger = logging.getLogger(__name__)


def classify_intent_node(state: dict) -> dict:
    """Identify what the user wants to know."""
    message = state.get("message", "").lower().strip()

    intent = "general"

    # Check database count questions BEFORE checking anomaly keywords.
    count_phrases = [
        "how many",
        "total number",
        "number of",
        "count of",
        "total count",
        "total",
    ]
    count_topics = [
        "reading",
        "anomal",
        "event",
        "record",
        "database",
    ]

    if (
        any(phrase in message for phrase in count_phrases)
        and any(topic in message for topic in count_topics)
    ):
        intent = "database_overview"

    elif (
        "current" in message
        or "right now" in message
        or "latest demand" in message
    ) and any(word in message for word in ["demand", "electricity", "energy"]):
        intent = "current_demand"

    elif (
        ("peak" in message and "demand" in message)
        or "highest demand" in message
        or "maximum demand" in message
        or "maximum electricity consumption" in message
        or "highest electricity consumption" in message
    ):
        intent = "peak_demand"

    elif (
        "high demand" in message
        or "high consumption" in message
        or "demand threshold" in message
        or "high-demand" in message
    ):
        intent = "high_demand"

    elif any(
        word in message
        for word in ["anomaly", "anomalies", "unusual", "abnormal"]
    ):
        intent = "anomalies"

    elif any(
        word in message
        for word in ["event", "events", "incident", "incidents"]
    ):
        intent = "events"

    elif any(
        word in message
        for word in [
            "analyze",
            "analyse",
            "efficiency",
            "opportunities",
            "consumption",
            "energy demand",
            "energy statistics",
            "renewable",
            "generation",
            "relationship",
            "trend",
            "trends",
            "overview",
            "summary",
            "average demand",
        ]
    ):
        intent = "energy_analysis"

    elif any(
        word in message
        for word in ["latest", "recent", "readings", "data"]
    ):
        intent = "recent_readings"

    else:
        follow_up_phrases = [
            "when did that happen",
            "what happened then",
            "what about that",
            "tell me more",
            "explain that",
            "why did it happen",
            "which date",
            "what date was that",
            "what time was it",
            "how about it",
            "that peak",
        ]

        if any(phrase in message for phrase in follow_up_phrases):
            history = state.get("chat_history", [])

            for item in reversed(history):
                if (
                    item.get("role") == "assistant"
                    and item.get("intent")
                ):
                    intent = item["intent"]
                    break

    return {"intent": intent}


def retrieve_data_node(state: dict) -> dict:
    """Retrieve the required information from MongoDB."""
    intent = state.get("intent", "general")

    try:
        data: dict[str, Any] = {}

        if intent == "database_overview":
            data["total_readings"] = data_service.count_readings()
            data["total_anomalies"] = data_service.count_anomalies()
            data["total_events"] = data_service.count_events()

        elif intent == "peak_demand":
            data["peak_demand"] = data_service.get_peak_demand()

        elif intent == "current_demand":
            data["latest_reading"] = data_service.get_latest_reading()

        elif intent == "high_demand":
            data["high_demand"] = data_service.get_high_demand_readings(
                limit=20
            )

        elif intent == "anomalies":
            data["total_anomalies"] = data_service.count_anomalies()
            data["anomalies"] = data_service.get_significant_anomalies(limit=20)

        elif intent == "events":
            data["total_events"] = data_service.count_events()
            data["events"] = data_service.get_events(limit=20)

        elif intent == "energy_analysis":
            # Retrieve all readings for calculations.
            data["readings"] = data_service.get_readings(limit=None)

            # Retrieve actual collection totals separately.
            data["total_readings"] = data_service.count_readings()
            data["total_anomalies"] = data_service.count_anomalies()
            data["total_events"] = data_service.count_events()

            # A small sample is enough to provide anomaly evidence.
            data["anomaly_sample"] = data_service.get_anomalies(
                limit=5
            )

            data["peak_demand"] = data_service.get_peak_demand()

        elif intent == "recent_readings":
            data["readings"] = data_service.get_readings(limit=20)

        else:
            data["suggestion"] = (
                "Ask about database counts, peak demand, high-demand "
                "periods, energy readings, anomalies, events, "
                "or energy efficiency opportunities."
            )

        return {
            "data": data,
            "error": None,
        }

    except Exception as exc:
        logger.exception("Energy data retrieval failed intent=%s", intent)
        return {
            "data": {},
            "error": str(exc),
        }


def analyze_energy_node(state: dict) -> dict:
    """Calculate energy metrics using retrieved MongoDB data."""
    if state.get("error"):
        return {"analytics": {}}

    intent = state.get("intent")
    data = state.get("data", {})

    analytics: dict[str, Any] = {}

    if intent == "database_overview":
        analytics["total_readings"] = data.get("total_readings", 0)
        analytics["total_anomalies"] = data.get("total_anomalies", 0)
        analytics["total_events"] = data.get("total_events", 0)

    elif intent == "anomalies":
        analytics["total_anomalies"] = data.get(
            "total_anomalies", 0
        )
        analytics["sample_records_retrieved"] = len(
            data.get("anomalies", [])
        )
        significant = data.get("anomalies", [])
        if significant:
            top = significant[0]
            analytics["most_significant_anomaly_score"] = top.get("Anomaly_Score")
            analytics["most_significant_anomaly_timestamp"] = top.get("Timestamp")
            analytics["most_significant_anomaly_demand_mw"] = top.get("Demand (MW)")
            analytics["anomaly_score_order"] = "descending; higher scores are more anomalous"

    elif intent == "current_demand":
        latest = data.get("latest_reading") or {}
        analytics["latest_demand_mw"] = latest.get("Demand (MW)")
        analytics["latest_reading_timestamp"] = latest.get("Timestamp")
        analytics["data_scope"] = "India-level electricity grid dataset, not facility-level telemetry"

    elif intent == "events":
        analytics["total_events"] = data.get("total_events", 0)
        analytics["sample_records_retrieved"] = len(
            data.get("events", [])
        )

    elif intent == "high_demand":
        result = data.get("high_demand", {})

        analytics["threshold_mw"] = result.get("threshold_mw")
        analytics["sample_records_retrieved"] = len(
            result.get("readings", [])
        )

    elif intent == "energy_analysis":
        readings = data.get("readings", [])

        demands = []
        wind_values = []
        solar_values = []
        renewable_percentages = []
        negative_solar_count = 0

        for row in readings:
            try:
                demand = float(row["Demand (MW)"])
                if demand > 0:
                    demands.append(demand)
            except (KeyError, TypeError, ValueError):
                demand = None

            try:
                wind = float(row["Wind (MW)"])
                wind_values.append(wind)
            except (KeyError, TypeError, ValueError):
                wind = None

            try:
                solar = float(row["Solar (MW)"])
                solar_values.append(solar)

                if solar < 0:
                    negative_solar_count += 1
            except (KeyError, TypeError, ValueError):
                solar = None

            if (
                demand is not None
                and wind is not None
                and solar is not None
                and demand > 0
            ):
                renewable_percentages.append(
                    ((wind + solar) / demand) * 100
                )

        if demands:
            analytics["average_demand_mw"] = round(
                sum(demands) / len(demands), 2
            )
            analytics["minimum_demand_mw"] = round(
                min(demands), 2
            )
            analytics["maximum_demand_mw"] = round(
                max(demands), 2
            )

        if wind_values:
            analytics["average_wind_mw"] = round(
                sum(wind_values) / len(wind_values), 2
            )

        if solar_values:
            analytics["average_solar_mw"] = round(
                sum(solar_values) / len(solar_values), 2
            )

        if renewable_percentages:
            analytics["average_renewable_contribution_percent"] = round(
                sum(renewable_percentages)
                / len(renewable_percentages),
                2,
            )

        paired = [
            (float(row["Demand (MW)"]), float(row["Wind (MW)"]) + float(row["Solar (MW)"]))
            for row in readings
            if row.get("Demand (MW)") is not None
            and row.get("Wind (MW)") is not None
            and row.get("Solar (MW)") is not None
        ]
        if len(paired) > 1:
            demand_values, renewable_values = zip(*paired)
            mean_demand = sum(demand_values) / len(demand_values)
            mean_renewable = sum(renewable_values) / len(renewable_values)
            covariance = sum(
                (demand - mean_demand) * (renewable - mean_renewable)
                for demand, renewable in paired
            )
            demand_variance = sum((demand - mean_demand) ** 2 for demand in demand_values)
            renewable_variance = sum((renewable - mean_renewable) ** 2 for renewable in renewable_values)
            denominator = math.sqrt(demand_variance * renewable_variance)
            if denominator:
                analytics["demand_renewable_generation_correlation"] = round(
                    covariance / denominator, 4
                )
                analytics["correlation_sample_count"] = len(paired)

        analytics["negative_solar_readings"] = negative_solar_count
        analytics["readings_analyzed"] = len(readings)
        analytics["total_readings"] = data.get("total_readings", 0)
        analytics["total_anomalies"] = data.get("total_anomalies", 0)
        analytics["total_events"] = data.get("total_events", 0)

        peak = data.get("peak_demand")

        if peak:
            analytics["peak_demand_mw"] = peak.get("Demand (MW)")
            analytics["peak_demand_timestamp"] = peak.get("Timestamp")

    return {"analytics": analytics}


def generate_response_node(state: dict) -> dict:
    """Generate a natural-language answer using Gemini."""
    global _gemini_service

    if state.get("error"):
        return {
            "answer": (
                "I could not retrieve the energy data from MongoDB. "
                "Please check the backend and database connection."
            ),
            "evidence": [],
            "provider": "gemini-error",
            "error": state.get("error"),
        }

    try:
        if _gemini_service is None:
            _gemini_service = GeminiService()

        intent = state.get("intent", "general")
        data = state.get("data", {})
        analytics = state.get("analytics", {})

        evidence = []

        if intent == "peak_demand":
            peak = data.get("peak_demand")
            if peak:
                evidence = [peak]

        elif intent == "current_demand":
            latest = data.get("latest_reading")
            if latest:
                evidence = [latest]

        elif intent == "high_demand":
            evidence = data.get(
                "high_demand", {}
            ).get("readings", [])[:5]

        elif intent == "anomalies":
            evidence = data.get("anomalies", [])[:5]

        elif intent == "events":
            evidence = data.get("events", [])[:5]

        elif intent == "energy_analysis":
            peak = data.get("peak_demand")
            if peak:
                evidence.append(peak)

            evidence.extend(data.get("anomaly_sample", []))

        elif intent == "recent_readings":
            evidence = data.get("readings", [])[:5]

        # Do not send all 12,984 readings to Gemini.
        # Send calculated metrics and database counts instead.
        if intent == "energy_analysis":
            data_for_gemini = {
                "total_readings": data.get("total_readings", 0),
                "total_anomalies": data.get("total_anomalies", 0),
                "total_events": data.get("total_events", 0),
            }
        else:
            data_for_gemini = data

        previous_history = state.get("chat_history", [])
        history_for_gemini = previous_history[-10:]

        answer = _gemini_service.generate_energy_answer(
            question=state.get("message", ""),
            intent=intent,
            analytics=analytics,
            evidence=evidence,
            data=data_for_gemini,
            chat_history=history_for_gemini,
        )

        updated_history = previous_history + [
            {
                "role": "user",
                "content": state.get("message", ""),
            },
            {
                "role": "assistant",
                "content": answer,
                "intent": intent,
            },
        ]

        updated_history = updated_history[-20:]

        return {
            "answer": answer,
            "evidence": evidence,
            "chat_history": updated_history,
            "provider": "gemini",
            "error": None,
        }

    except Exception as exc:
        logger.exception(
            "Gemini response generation failed model=%s intent=%s",
            getattr(_gemini_service, "model_name", "uninitialized"),
            state.get("intent", "general"),
        )

        return {
            "answer": (
                "I could retrieve the energy information, but Gemini "
                "could not generate a response. Please check the "
                "Gemini API configuration and try again."
            ),
            "evidence": [],
            "provider": "gemini-error",
            "error": str(exc),
        }
