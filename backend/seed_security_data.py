
import os
import random
from datetime import datetime, timedelta

from pymongo import MongoClient, ASCENDING, DESCENDING
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["facilityops"]

events_collection = db["security_events"]
rules_collection = db["security_rules"]

random.seed(42)

FACILITIES = [
    {
        "facility_id": "FAC-001",
        "facility_name": "City General Hospital",
        "zones": [
            "Z-H01", "Z-H02", "Z-H03", "Z-H04",
            "Z-H05", "Z-H06", "Z-H07", "Z-H08",
        ],
    },
    {
        "facility_id": "FAC-002",
        "facility_name": "Infy Tech Park",
        "zones": [
            "Z-T01", "Z-T02", "Z-T03", "Z-T04",
            "Z-T05", "Z-T06", "Z-T07", "Z-T08",
        ],
    },
]

EVENT_TYPES = [
    {
        "event_type": "tailgating",
        "description": "Multiple people entered through a single authorized access session",
        "severity": "High",
        "access_result": "suspicious",
        "weight": 20,
    },
    {
        "event_type": "denied_access",
        "description": "Access attempt denied by the access control system",
        "severity": "Medium",
        "access_result": "denied",
        "weight": 25,
    },
    {
        "event_type": "restricted_area_access",
        "description": "Unauthorized access attempt detected in a restricted zone",
        "severity": "Critical",
        "access_result": "denied",
        "weight": 15,
    },
    {
        "event_type": "forced_door",
        "description": "Door sensor detected a forced entry condition",
        "severity": "Critical",
        "access_result": "forced",
        "weight": 10,
    },
    {
        "event_type": "after_hours_access",
        "description": "Access activity detected outside normal operating hours",
        "severity": "High",
        "access_result": "suspicious",
        "weight": 15,
    },
    {
        "event_type": "loitering",
        "description": "An individual remained near a monitored area for an extended period",
        "severity": "Medium",
        "access_result": "observed",
        "weight": 10,
    },
    {
        "event_type": "visitor_overstay",
        "description": "Visitor remained inside the facility beyond the permitted visit duration",
        "severity": "Low",
        "access_result": "observed",
        "weight": 5,
    },
]

SECURITY_RULES = [
    {
        "rule_id": "SEC-RULE-001",
        "name": "Tailgating Detection",
        "event_type": "tailgating",
        "severity": "High",
        "enabled": True,
        "description": "Generate an alert when multiple people enter using one access session.",
        "recommended_action": "Review access logs and camera footage.",
    },
    {
        "rule_id": "SEC-RULE-002",
        "name": "Repeated Access Denial",
        "event_type": "denied_access",
        "severity": "Medium",
        "enabled": True,
        "description": "Flag denied access attempts for security review.",
        "recommended_action": "Verify identity and review access permissions.",
    },
    {
        "rule_id": "SEC-RULE-003",
        "name": "Restricted Area Protection",
        "event_type": "restricted_area_access",
        "severity": "Critical",
        "enabled": True,
        "description": "Detect unauthorized attempts to access restricted zones.",
        "recommended_action": "Notify security personnel and investigate immediately.",
    },
    {
        "rule_id": "SEC-RULE-004",
        "name": "Forced Door Detection",
        "event_type": "forced_door",
        "severity": "Critical",
        "enabled": True,
        "description": "Detect forced entry using door sensor events.",
        "recommended_action": "Dispatch security personnel to inspect the door.",
    },
    {
        "rule_id": "SEC-RULE-005",
        "name": "After Hours Access",
        "event_type": "after_hours_access",
        "severity": "High",
        "enabled": True,
        "description": "Flag suspicious access activity outside operating hours.",
        "recommended_action": "Verify authorization and review camera footage.",
    },
    {
        "rule_id": "SEC-RULE-006",
        "name": "Loitering Detection",
        "event_type": "loitering",
        "severity": "Medium",
        "enabled": True,
        "description": "Flag prolonged presence in monitored areas.",
        "recommended_action": "Review camera footage and verify the reason for presence.",
    },
    {
        "rule_id": "SEC-RULE-007",
        "name": "Visitor Overstay",
        "event_type": "visitor_overstay",
        "severity": "Low",
        "enabled": True,
        "description": "Detect visitors exceeding their permitted visit duration.",
        "recommended_action": "Contact reception to verify visitor status.",
    },
]


def generate_security_events(count=300):
    now = datetime.now()
    start_time = now - timedelta(days=90)

    events = []

    for index in range(count):
        facility = random.choice(FACILITIES)
        event_config = random.choices(
            EVENT_TYPES,
            weights=[item["weight"] for item in EVENT_TYPES],
            k=1,
        )[0]

        event_time = start_time + timedelta(
            seconds=random.randint(
                0,
                int((now - start_time).total_seconds()),
            )
        )

        zone_id = random.choice(facility["zones"])

        # Make after-hours events occur outside normal working hours.
        if event_config["event_type"] == "after_hours_access":
            event_time = event_time.replace(
                hour=random.choice([0, 1, 2, 3, 4, 22, 23]),
                minute=random.randint(0, 59),
                second=0,
            )

        event_id = f"SEC-EVT-{index + 1:05d}"

        events.append({
            "event_id": event_id,
            "facility_id": facility["facility_id"],
            "facility_name": facility["facility_name"],
            "zone_id": zone_id,
            "event_type": event_config["event_type"],
            "description": event_config["description"],
            "severity": event_config["severity"],
            "access_result": event_config["access_result"],
            "timestamp": event_time,
            "source": random.choice([
                "Access Control System",
                "Door Sensor",
                "CCTV Analytics",
                "Visitor Management System",
            ]),
            "evidence": {
                "camera_id": f"CAM-{random.randint(1, 20):03d}",
                "sensor_id": f"SENSOR-{random.randint(1, 30):03d}",
                "confidence": round(random.uniform(0.82, 0.99), 2),
            },
            "status": "New",
            "data_source": "simulated",
            "created_at": now,
        })

    return events


def seed_security_data():
    print("=" * 60)
    print("SECURITY INTELLIGENCE DATA SEEDING")
    print("=" * 60)

    print("\nPreparing security rules...")

    for rule in SECURITY_RULES:
        rules_collection.replace_one(
            {"rule_id": rule["rule_id"]},
            rule,
            upsert=True,
        )

    print(f"Security rules configured: {len(SECURITY_RULES)}")

    print("\nGenerating simulated security events...")

    events = generate_security_events(300)

    for event in events:
        events_collection.replace_one(
            {"event_id": event["event_id"]},
            event,
            upsert=True,
        )

    events_collection.create_index(
        [("event_id", ASCENDING)],
        unique=True,
    )
    events_collection.create_index(
        [("facility_id", ASCENDING), ("timestamp", DESCENDING)]
    )
    events_collection.create_index(
        [("event_type", ASCENDING)]
    )
    events_collection.create_index(
        [("severity", ASCENDING)]
    )

    rules_collection.create_index(
        [("rule_id", ASCENDING)],
        unique=True,
    )

    print("\n" + "=" * 60)
    print("SECURITY DATA SEEDING COMPLETED")
    print("=" * 60)

    print(f"Security events: {events_collection.count_documents({})}")
    print(f"Security rules: {rules_collection.count_documents({})}")

    print("\nEvents by type:")
    for result in events_collection.aggregate([
        {
            "$group": {
                "_id": "$event_type",
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]):
        print(f"{result['_id']}: {result['count']}")

    print("\nEvents by facility:")
    for result in events_collection.aggregate([
        {
            "$group": {
                "_id": "$facility_id",
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]):
        print(f"{result['_id']}: {result['count']}")

    print("\nAll security records use data_source='simulated'.")

    client.close()


if __name__ == "__main__":
    seed_security_data()
