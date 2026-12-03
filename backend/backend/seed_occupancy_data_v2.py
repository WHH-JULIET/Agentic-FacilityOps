
from datetime import datetime, timedelta
import random
import math

# =========================================================
# CONFIGURATION
# =========================================================

DAYS = 90
RANDOM_SEED = 42

random.seed(RANDOM_SEED)

# =========================================================
# FACILITIES AND ZONES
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
# HOURLY ACTIVITY PROFILES
# =========================================================

def hourly_activity(hour, facility_type, zone_name):

    profiles = {

        "OPD": [
            0.12, 0.10, 0.09, 0.08, 0.08, 0.10,
            0.18, 0.45, 0.75, 0.90, 1.00, 0.95,
            0.85, 0.90, 0.95, 0.90, 0.80, 0.65,
            0.45, 0.35, 0.25, 0.20, 0.15, 0.12
        ],

        "Emergency": [
            0.55, 0.50, 0.48, 0.45, 0.45, 0.48,
            0.52, 0.58, 0.65, 0.70, 0.72, 0.75,
            0.78, 0.76, 0.74, 0.72, 0.75, 0.80,
            0.85, 0.82, 0.78, 0.72, 0.65, 0.60
        ],

        "Pharmacy": [
            0.12, 0.10, 0.10, 0.08, 0.08, 0.10,
            0.20, 0.40, 0.65, 0.80, 0.85, 0.90,
            0.80, 0.85, 0.90, 0.85, 0.75, 0.60,
            0.50, 0.40, 0.30, 0.25, 0.20, 0.15
        ],

        "Waiting Area": [
            0.10, 0.08, 0.08, 0.08, 0.08, 0.10,
            0.25, 0.50, 0.75, 0.90, 0.95, 0.90,
            0.85, 0.90, 0.95, 0.90, 0.80, 0.65,
            0.50, 0.40, 0.30, 0.20, 0.15, 0.12
        ],

        "Open Office Floor 1": [
            0.03, 0.02, 0.02, 0.02, 0.02, 0.03,
            0.05, 0.20, 0.55, 0.80, 0.92, 0.95,
            0.85, 0.92, 0.95, 0.90, 0.85, 0.70,
            0.45, 0.20, 0.08, 0.05, 0.03, 0.03
        ],

        "Open Office Floor 2": [
            0.03, 0.02, 0.02, 0.02, 0.02, 0.03,
            0.05, 0.18, 0.50, 0.78, 0.90, 0.94,
            0.82, 0.90, 0.94, 0.90, 0.82, 0.68,
            0.42, 0.18, 0.08, 0.05, 0.03, 0.03
        ]
    }

    if zone_name in profiles:
        return profiles[zone_name][hour]

    if facility_type == "Hospital":

        if zone_name == "ICU":
            return 0.82 + 0.04 * math.sin(hour * math.pi / 12)

        if zone_name == "Cafeteria":
            return 0.85 if hour in [8, 9, 13, 14, 19, 20] else 0.18

        if zone_name == "Reception":
            return 0.85 if 8 <= hour <= 18 else 0.25

        if zone_name == "Parking":
            return 0.80 if 8 <= hour <= 19 else 0.25

    else:

        if zone_name == "Cafeteria":
            return 0.90 if hour in [12, 13, 14] else 0.15

        if zone_name == "Meeting Rooms":
            return 0.75 if 10 <= hour <= 16 else 0.10

        if zone_name == "Lobby":
            return 0.75 if hour in [8, 9, 10, 17, 18, 19] else 0.20

        if zone_name == "Parking":
            return 0.85 if hour in [8, 9, 10, 17, 18, 19] else 0.25

        if zone_name == "Training Room":
            return 0.80 if 10 <= hour <= 16 else 0.05

        if zone_name == "Recreation Area":
            return 0.70 if hour in [12, 13, 14, 17, 18, 19] else 0.10

    return 0.30


# =========================================================
# PREDICTABLE EVENT SCENARIOS
# =========================================================

def event_multiplier(timestamp, facility_type, zone_name):

    hour = timestamp.hour
    weekday = timestamp.weekday()

    multiplier = 1.0

    # Hospital weekday morning rush.
    if facility_type == "Hospital" and weekday < 5:
        if zone_name in ["OPD", "Waiting Area", "Pharmacy"]:
            if 8 <= hour <= 11:
                multiplier *= 1.12

    # Hospital emergency evening rush.
    if facility_type == "Hospital" and zone_name == "Emergency":
        if 17 <= hour <= 21:
            multiplier *= 1.08

    # Tech park weekday working hours.
    if facility_type == "Tech Park" and weekday < 5:
        if zone_name.startswith("Open Office"):
            if 9 <= hour <= 17:
                multiplier *= 1.05

    # Recurring training sessions on selected weekdays.
    if (
        facility_type == "Tech Park"
        and zone_name == "Training Room"
        and weekday in [1, 3]
        and 10 <= hour <= 16
    ):
        multiplier *= 1.20

    return multiplier


# =========================================================
# GENERATE ONE READING
# =========================================================

def generate_reading(facility, zone, timestamp, previous_utilization):

    hour = timestamp.hour
    weekday = timestamp.weekday()

    zone_name = zone["zone_name"]
    facility_type = facility["facility_type"]
    capacity = zone["capacity"]
    base = zone["base_occupancy"]

    activity = hourly_activity(
        hour,
        facility_type,
        zone_name
    )

    # Weekend adjustments.
    if weekday >= 5:

        if facility_type == "Tech Park":
            activity *= 0.15
        else:
            activity *= 0.85

    multiplier = event_multiplier(
        timestamp,
        facility_type,
        zone_name
    )

    # Slowly changing occupancy.
    target_utilization = base * activity * multiplier

    # Smooth transition from previous hour.
    utilization = (
        0.65 * previous_utilization
        + 0.35 * target_utilization
    )

    # Small random variation.
    utilization += random.gauss(0, 0.025)

    utilization = max(0.02, min(utilization, 0.95))

    # Predictable overcrowding scenarios.
    overcrowding_event = False

    if facility_type == "Hospital":
        if zone_name in ["OPD", "Waiting Area", "Emergency"]:
            overcrowding_event = (
                weekday < 5
                and 8 <= hour <= 11
                and random.random() < 0.025
            )

    if facility_type == "Tech Park":
        if zone_name == "Meeting Rooms":
            overcrowding_event = (
                weekday < 5
                and 10 <= hour <= 16
                and random.random() < 0.015
            )

    if overcrowding_event:
        utilization = random.uniform(1.05, 1.18)

    occupancy_count = max(
        0,
        int(round(capacity * utilization))
    )

    return {
        "facility_id": facility["facility_id"],
        "facility_name": facility["facility_name"],
        "zone_id": zone["zone_id"],
        "zone_name": zone_name,
        "zone_type": zone["zone_type"],
        "timestamp": timestamp,
        "occupancy_count": occupancy_count,
        "capacity": capacity,
        "utilization_percentage": round(
            occupancy_count / capacity * 100,
            2
        ),
        "is_overcrowded": occupancy_count > capacity,
        "data_source": "simulated_v2"
    }, utilization


# =========================================================
# GENERATE DATA IN MEMORY
# =========================================================

def generate_dataset():

    now = datetime.now().replace(
        minute=0,
        second=0,
        microsecond=0
    )

    start_time = now - timedelta(days=DAYS)

    readings = []

    total_hours = DAYS * 24

    for facility in FACILITIES:

        for zone_id, zone_name, capacity, base in facility["zones"]:

            zone = {
                "zone_id": zone_id,
                "zone_name": zone_name,
                "zone_type": zone_name,
                "capacity": capacity,
                "base_occupancy": base
            }

            previous_utilization = base * 0.20

            for hour_index in range(total_hours):

                timestamp = start_time + timedelta(hours=hour_index)

                reading, previous_utilization = generate_reading(
                    facility,
                    zone,
                    timestamp,
                    previous_utilization
                )

                readings.append(reading)

    return readings


# =========================================================
# VALIDATE AND SUMMARIZE
# =========================================================

def main():

    print("=" * 65)
    print("OCCUPANCY GENERATOR V2 - SAFE TEST")
    print("=" * 65)

    readings = generate_dataset()

    total = len(readings)

    overcrowded = sum(
        1 for r in readings if r["is_overcrowded"]
    )

    normal = total - overcrowded

    average_occupancy = sum(
        r["occupancy_count"] for r in readings
    ) / total

    print("\nTotal readings:", total)
    print("Normal readings:", normal)
    print("Overcrowding readings:", overcrowded)

    print(
        "Overcrowding percentage:",
        round(overcrowded / total * 100, 2),
        "%"
    )

    print(
        "Average occupancy count:",
        round(average_occupancy, 2)
    )

    print("\nFacility summary:")

    for facility in FACILITIES:

        facility_readings = [
            r for r in readings
            if r["facility_id"] == facility["facility_id"]
        ]

        facility_overcrowding = sum(
            1 for r in facility_readings
            if r["is_overcrowded"]
        )

        print(
            facility["facility_id"],
            "| Readings:", len(facility_readings),
            "| Overcrowding:", facility_overcrowding
        )

    print("\nSample records:")

    for reading in readings[:5]:
        print(reading)

    print("\nNo MongoDB records were changed.")
    print("V2 generator test completed successfully.")


if __name__ == "__main__":
    main()
