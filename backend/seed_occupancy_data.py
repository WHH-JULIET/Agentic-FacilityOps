
from datetime import datetime, timedelta
from pymongo import MongoClient, ASCENDING
import random
import math


# =========================================================
# CONFIGURATION
# =========================================================

MONGO_URL = "mongodb://localhost:27017/"
DATABASE_NAME = "facilityops"

DAYS = 90
HOURS_PER_DAY = 24
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

client = MongoClient(
    MONGO_URL,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]

facilities_collection = db["occupancy_facilities"]
zones_collection = db["occupancy_zones"]
readings_collection = db["occupancy_readings"]


# =========================================================
# FACILITY AND ZONE DEFINITIONS
# =========================================================

FACILITIES = [
    {
        "facility_id": "FAC-001",
        "facility_name": "City General Hospital",
        "facility_type": "Hospital",
        "location": "Visakhapatnam",
        "zones": [
            ("Z-H01", "OPD", 120, 0.65),
            ("Z-H02", "Emergency", 60, 0.45),
            ("Z-H03", "Pharmacy", 45, 0.35),
            ("Z-H04", "Waiting Area", 100, 0.70),
            ("Z-H05", "ICU", 30, 0.55),
            ("Z-H06", "Cafeteria", 80, 0.30),
            ("Z-H07", "Reception", 50, 0.40),
            ("Z-H08", "Parking", 150, 0.35),
        ]
    },
    {
        "facility_id": "FAC-002",
        "facility_name": "Infy Tech Park",
        "facility_type": "Tech Park",
        "location": "Visakhapatnam",
        "zones": [
            ("Z-T01", "Open Office Floor 1", 150, 0.70),
            ("Z-T02", "Open Office Floor 2", 140, 0.65),
            ("Z-T03", "Cafeteria", 100, 0.35),
            ("Z-T04", "Meeting Rooms", 60, 0.30),
            ("Z-T05", "Lobby", 80, 0.40),
            ("Z-T06", "Parking", 200, 0.45),
            ("Z-T07", "Training Room", 70, 0.25),
            ("Z-T08", "Recreation Area", 50, 0.20),
        ]
    }
]


# =========================================================
# OCCUPANCY PATTERN
# =========================================================

def hourly_activity(hour, facility_type, zone_name):

    # Hospital activity continues throughout the day.
    if facility_type == "Hospital":

        if zone_name in ["OPD", "Waiting Area", "Pharmacy"]:
            if 8 <= hour <= 17:
                return 1.0
            elif 18 <= hour <= 21:
                return 0.55
            else:
                return 0.20

        if zone_name == "Emergency":
            return 0.75 if 8 <= hour <= 22 else 0.55

        if zone_name == "ICU":
            return 0.85

        if zone_name == "Cafeteria":
            return 0.85 if hour in [8, 9, 13, 14, 19, 20] else 0.20

        if zone_name == "Reception":
            return 0.85 if 8 <= hour <= 18 else 0.25

        if zone_name == "Parking":
            return 0.80 if 8 <= hour <= 19 else 0.25

    # Tech Park activity is concentrated on working hours.
    else:

        if zone_name.startswith("Open Office"):
            if 9 <= hour <= 17:
                return 1.0
            elif 8 <= hour < 9 or 17 < hour <= 19:
                return 0.55
            else:
                return 0.05

        if zone_name == "Cafeteria":
            return 0.90 if hour in [12, 13, 14] else 0.15

        if zone_name == "Meeting Rooms":
            return 0.75 if 10 <= hour <= 16 else 0.10

        if zone_name == "Lobby":
            return 0.75 if 8 <= hour <= 10 or 17 <= hour <= 19 else 0.20

        if zone_name == "Parking":
            return 0.85 if 8 <= hour <= 10 or 17 <= hour <= 19 else 0.25

        if zone_name == "Training Room":
            return 0.80 if 10 <= hour <= 16 else 0.05

        if zone_name == "Recreation Area":
            return 0.70 if 12 <= hour <= 14 or 17 <= hour <= 19 else 0.10

    return 0.30


# =========================================================
# GENERATE OCCUPANCY RECORDS
# =========================================================

def generate_reading(
    facility,
    zone,
    timestamp,
    base_occupancy
):

    hour = timestamp.hour
    weekday = timestamp.weekday()

    activity = hourly_activity(
        hour,
        facility["facility_type"],
        zone["zone_name"]
    )

    # Weekend adjustment.
    if weekday >= 5:

        if facility["facility_type"] == "Tech Park":
            activity *= 0.15
        else:
            activity *= 0.85

    # Small natural variation.
    variation = random.uniform(-0.10, 0.10)

    utilization = base_occupancy * activity + variation

    utilization = max(0.02, min(utilization, 0.95))

    capacity = zone["capacity"]

    # Occasionally simulate an overcrowding incident.
    overcrowding_event = random.random() < 0.008

    if overcrowding_event:
        utilization = random.uniform(1.05, 1.25)

    occupancy_count = max(
        0,
        int(round(capacity * utilization))
    )

    utilization_percentage = round(
        (occupancy_count / capacity) * 100,
        2
    )

    return {
        "facility_id": facility["facility_id"],
        "facility_name": facility["facility_name"],
        "zone_id": zone["zone_id"],
        "zone_name": zone["zone_name"],
        "zone_type": zone["zone_type"],
        "timestamp": timestamp,
        "occupancy_count": occupancy_count,
        "capacity": capacity,
        "utilization_percentage": utilization_percentage,
        "is_overcrowded": occupancy_count > capacity,
        "data_source": "simulated"
    }


# =========================================================
# SEED DATABASE
# =========================================================

def seed_database():

    print("=" * 60)
    print("FACILITYOPS OCCUPANCY DATA GENERATOR")
    print("=" * 60)

    client.admin.command("ping")

    print("\nMongoDB connected successfully.")

    # Clear only the three new occupancy collections.
    facilities_collection.delete_many({})
    zones_collection.delete_many({})
    readings_collection.delete_many({})

    print("Existing occupancy records cleared.")

    now = datetime.now().replace(
        minute=0,
        second=0,
        microsecond=0
    )

    start_time = now - timedelta(days=DAYS)

    # Insert facilities and zones.
    all_zones = []

    for facility in FACILITIES:

        facility_document = {
            "facility_id": facility["facility_id"],
            "facility_name": facility["facility_name"],
            "facility_type": facility["facility_type"],
            "location": facility["location"],
            "number_of_zones": len(facility["zones"]),
            "data_source": "simulated"
        }

        facilities_collection.insert_one(facility_document)

        for zone_id, zone_name, capacity, base_occupancy in facility["zones"]:

            zone_document = {
                "facility_id": facility["facility_id"],
                "zone_id": zone_id,
                "zone_name": zone_name,
                "zone_type": zone_name,
                "capacity": capacity,
                "base_occupancy": base_occupancy,
                "data_source": "simulated"
            }

            zones_collection.insert_one(zone_document)

            all_zones.append({
                "facility": facility,
                "zone": zone_document
            })

    print("\nFacilities inserted:", len(FACILITIES))
    print("Zones inserted:", len(all_zones))

    # Generate hourly records.
    total_hours = DAYS * HOURS_PER_DAY

    batch = []
    total_inserted = 0

    for hour_index in range(total_hours):

        timestamp = start_time + timedelta(hours=hour_index)

        for item in all_zones:

            reading = generate_reading(
                item["facility"],
                item["zone"],
                timestamp,
                item["zone"]["base_occupancy"]
            )

            batch.append(reading)

        if len(batch) >= 1000:

            readings_collection.insert_many(batch)

            total_inserted += len(batch)
            batch.clear()

        if (hour_index + 1) % 240 == 0:
            print(
                f"Generated {hour_index + 1}/{total_hours} hours"
            )

    if batch:
        readings_collection.insert_many(batch)
        total_inserted += len(batch)

    # Create indexes for future analytics.
    readings_collection.create_index([
        ("facility_id", ASCENDING),
        ("zone_id", ASCENDING),
        ("timestamp", ASCENDING)
    ], unique=True)

    readings_collection.create_index(
        [("timestamp", ASCENDING)]
    )

    readings_collection.create_index(
        [("is_overcrowded", ASCENDING)]
    )

    zones_collection.create_index(
        [("facility_id", ASCENDING), ("zone_id", ASCENDING)],
        unique=True
    )

    # Final statistics.
    overcrowding_count = readings_collection.count_documents({
        "is_overcrowded": True
    })

    print("\n" + "=" * 60)
    print("OCCUPANCY DATA GENERATION COMPLETED")
    print("=" * 60)

    print("Facilities:", facilities_collection.count_documents({}))
    print("Zones:", zones_collection.count_documents({}))
    print("Occupancy readings:", total_inserted)
    print("Overcrowding readings:", overcrowding_count)

    print("Start:", start_time)
    print("End:", now - timedelta(hours=1))

    print("\nMongoDB collections:")
    print("1. occupancy_facilities")
    print("2. occupancy_zones")
    print("3. occupancy_readings")

    print("\nData source: simulated")

    client.close()


# =========================================================
# EXECUTION
# =========================================================

if __name__ == "__main__":
    seed_database()
