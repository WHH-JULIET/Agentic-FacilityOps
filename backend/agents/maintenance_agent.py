
import os
import json
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from pymongo import MongoClient
from langgraph.graph import StateGraph, START, END
from google import genai

# Load environment variables
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


# =====================================================
# STATE
# =====================================================

class MaintenanceState(TypedDict):
    question: str
    context: dict
    answer: str


# =====================================================
# MONGODB
# =====================================================

client = MongoClient("mongodb://localhost:27017/")
db = client["facilityops"]

assets_collection = db["maintenance_assets"]
readings_collection = db["asset_sensor_readings"]
schedules_collection = db["maintenance_schedules"]
alerts_collection = db["maintenance_alerts"]
work_orders_collection = db["maintenance_work_orders"]


# =====================================================
# LOCAL ANSWER GENERATION
# =====================================================

def generate_local_answer(question, context):

    q = question.lower()

    assets = context.get("assets", [])
    readings = context.get("recent_sensor_readings", [])
    schedules = context.get("maintenance_schedules", [])
    alerts = context.get("maintenance_alerts", [])
    work_orders = context.get("maintenance_work_orders", [])

    lines = ["FacilityOps Maintenance Agent\n"]

    # 1. WORK ORDERS
    if any(word in q for word in [
        "work order", "work orders", "task", "repair task"
    ]):

        lines.append("MAINTENANCE WORK ORDERS")

        if work_orders:
            for order in work_orders:
                lines.append(
                    f"- {order.get('work_order_id')}: "
                    f"{order.get('asset_name', order.get('asset_id'))} | "
                    f"Priority: {order.get('priority')} | "
                    f"Health: {order.get('health_score')}/100 | "
                    f"Status: {order.get('work_order_status')} | "
                    f"Date: {order.get('recommended_date')}"
                )

                tasks = order.get("recommended_tasks", [])

                if tasks:
                    lines.append(
                        "  Recommended tasks: "
                        + "; ".join(tasks)
                    )

        else:
            lines.append("No work orders found.")

    # 2. CRITICAL ASSETS
    elif any(word in q for word in [
        "critical", "attention", "maintenance", "health", "risk"
    ]):

        critical = [
            s for s in schedules
            if str(s.get("status", "")).lower() == "critical"
        ]

        warning = [
            s for s in schedules
            if str(s.get("status", "")).lower() == "warning"
        ]

        lines.append("ASSETS REQUIRING ATTENTION")

        if critical:
            lines.append("\nCritical assets:")

            for item in critical:
                lines.append(
                    f"- {item.get('asset_name', item.get('asset_id'))}: "
                    f"Health score {item.get('health_score')}/100. "
                    f"Issues: {', '.join(item.get('issues', []))}. "
                    f"Recommended date: {item.get('recommended_date')}"
                )

        else:
            lines.append("\nNo critical assets found.")

        if warning:
            lines.append("\nWarning assets:")

            for item in warning:
                lines.append(
                    f"- {item.get('asset_name', item.get('asset_id'))}: "
                    f"Health score {item.get('health_score')}/100. "
                    f"Issues: {', '.join(item.get('issues', []))}"
                )

        if not critical and not warning:
            lines.append("No critical or warning schedules found.")

    # 3. SCHEDULES
    elif any(word in q for word in [
        "schedule", "upcoming", "due", "date", "plan"
    ]):

        lines.append("MAINTENANCE SCHEDULES")

        if schedules:
            for item in schedules:
                lines.append(
                    f"- {item.get('asset_name', item.get('asset_id'))}: "
                    f"{item.get('maintenance_type')} | "
                    f"Date: {item.get('recommended_date')} | "
                    f"Priority: {item.get('status')} | "
                    f"Health: {item.get('health_score')}/100"
                )

        else:
            lines.append("No maintenance schedules found.")

    # 4. ALERTS
    elif "alert" in q:

        lines.append("MAINTENANCE ALERTS")

        if alerts:
            for alert in alerts:
                lines.append(
                    f"- {alert.get('asset_name', alert.get('asset_id'))}: "
                    f"{alert.get('severity')} | "
                    f"{alert.get('message')} | "
                    f"Status: {alert.get('status')}"
                )

        else:
            lines.append("No maintenance alerts found.")

    # 5. SENSOR READINGS
    elif any(word in q for word in [
        "sensor", "temperature", "vibration", "pressure", "reading"
    ]):

        lines.append("RECENT SENSOR READINGS")

        if readings:
            for reading in readings:
                lines.append(
                    f"- {reading.get('asset_id')}: "
                    f"Temperature: {reading.get('temperature')}, "
                    f"Vibration: {reading.get('vibration')}, "
                    f"Runtime: {reading.get('runtime_hours')} hours, "
                    f"Pressure: {reading.get('pressure')}"
                )

        else:
            lines.append("No sensor readings found.")

    # 6. ASSET INVENTORY
    elif any(word in q for word in [
        "asset", "equipment", "machine", "list"
    ]):

        lines.append("REGISTERED ASSETS")

        if assets:
            for asset in assets:
                lines.append(
                    f"- {asset.get('asset_id')}: "
                    f"{asset.get('name')} | "
                    f"Type: {asset.get('type')} | "
                    f"Location: {asset.get('location')}"
                )

        else:
            lines.append("No assets found.")

    # 7. GENERAL QUESTIONS
    else:

        lines.append(
            "I can help with asset health, maintenance schedules, "
            "alerts, work orders, and sensor readings."
        )

        lines.append("\nAvailable maintenance data:")
        lines.append(f"- Assets: {len(assets)}")
        lines.append(f"- Sensor readings: {len(readings)}")
        lines.append(f"- Schedules: {len(schedules)}")
        lines.append(f"- Alerts: {len(alerts)}")
        lines.append(f"- Work orders: {len(work_orders)}")

    lines.append(
        "\nNote: Sensor data is simulated. Health scores are rule-based "
        "indicators, and maintenance dates are estimates."
    )

    return "\n".join(lines)


# =====================================================
# CONTEXT RETRIEVAL NODE
# =====================================================

def retrieve_maintenance_context(state: MaintenanceState):

    assets = list(
        assets_collection.find({}, {"_id": 0})
    )

    readings = list(
        readings_collection.find({}, {"_id": 0})
        .sort("timestamp", -1)
        .limit(10)
    )

    schedules = list(
        schedules_collection.find({}, {"_id": 0})
    )

    alerts = list(
        alerts_collection.find({}, {"_id": 0})
    )

    work_orders = list(
        work_orders_collection.find({}, {"_id": 0})
    )

    context = {
        "assets": assets,
        "recent_sensor_readings": readings,
        "maintenance_schedules": schedules,
        "maintenance_alerts": alerts,
        "maintenance_work_orders": work_orders,
    }

    return {"context": context}


# =====================================================
# GEMINI NODE
# =====================================================

def generate_maintenance_answer(state: MaintenanceState):

    context = state["context"]
    question = state["question"]

    # Prepare fallback first
    local_answer = generate_local_answer(question, context)

    use_gemini = os.getenv(
        "MAINTENANCE_USE_GEMINI", "false"
    ).lower() == "true"

    api_key = os.getenv("GOOGLE_API_KEY")

    if not use_gemini or not api_key:
        return {"answer": local_answer}

    try:

        client_ai = genai.Client(api_key=api_key)

        model = os.getenv(
            "GEMINI_MODEL", "gemma-4-31b-it"
        )

        prompt = f"""
You are FacilityOps Maintenance Agent.

You are an intelligent facility maintenance assistant.

Answer the user's question using ONLY the provided
facility maintenance data.

INSTRUCTIONS:

- Use only the supplied data.
- Never invent asset information or sensor readings.
- Explain asset health scores when relevant.
- Identify critical assets when relevant.
- Explain maintenance alerts and schedules.
- Explain work orders and their recommended tasks.
- Suggest practical maintenance actions based on the data.
- Sensor data is simulated.
- Health scores are rule-based indicators.
- Health scores are NOT validated failure probabilities.
- Maintenance dates are estimates.
- Clearly state when information is unavailable.
- Use readable headings and bullet points.
- Keep the answer relevant to the question.

FACILITY MAINTENANCE DATA:

{json.dumps(context, default=str, indent=2)}

USER QUESTION:

{question}
"""

        response = client_ai.models.generate_content(
            model=model,
            contents=prompt
        )

        answer = response.text

        if answer and answer.strip():
            print("Maintenance Agent: Gemini response generated.")
            return {"answer": answer}

    except Exception as error:

        print("Gemini unavailable:", str(error))

    # Fallback
    print("Maintenance Agent: Using local fallback.")

    return {"answer": local_answer}


# =====================================================
# LANGGRAPH
# =====================================================

graph_builder = StateGraph(MaintenanceState)

graph_builder.add_node(
    "retrieve_context",
    retrieve_maintenance_context
)

graph_builder.add_node(
    "generate_answer",
    generate_maintenance_answer
)

graph_builder.add_edge(START, "retrieve_context")

graph_builder.add_edge(
    "retrieve_context",
    "generate_answer"
)

graph_builder.add_edge("generate_answer", END)

maintenance_graph = graph_builder.compile()


# =====================================================
# PUBLIC FUNCTION
# =====================================================

def ask_maintenance_agent(question: str):

    result = maintenance_graph.invoke({
        "question": question,
        "context": {},
        "answer": ""
    })

    return result["answer"]
