
from datetime import datetime, timedelta
import random
import math

DAYS = 90
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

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


def hourly_activity(hour, facility_type, zone_name):

    profiles = {
        "OPD": [
            .12, .10, .09, .08, .08, .10,
            .18, .45, .75, .90, 1.00, .95,
            .85, .90, .95, .90, .80, .65,
            .45, .35, .25, .20, .15, .12
        ],
        "Emergency": [
            .55, .50, .48, .45, .45, .48,
            .52, .58, .65, .70, .72, .75,
            .78, .76, .74, .72, .75, .80,
            .85, .82, .78, .72, .65, .60
        ],
        "Pharmacy": [
            .12, .10, .10, .08, .08, .10,
            .20, .40, .65, .80, .85, .90,
            .80, .85, .90, .85, .75, .60,
            .50, .40, .30, .25, .20, .15
        ],
        "Waiting Area": [
            .10, .08, .08, .08, .08, .10,
            .25, .50, .75, .90, .95, .90,
            .85, .90, .95, .90, .80, .65,
            .50, .40, .30, .20, .15, .12
        ],
        "Open Office Floor 1": [
            .03, .02, .02, .02, .02, .03,
            .05, .20, .55, .80, .92, .95,
            .85, .92, .95, .90, .85, .70,
            .45, .20, .08, .05, .03, .03
        ],
        "Open Office Floor 2": [
            .03, .02, .02, .02, .02, .03,
            .05, .18, .50, .78, .90, .94,
            .82, .90, .94, .90, .82, .68,
            .42, .18, .08, .05, .03, .03
        ]
    }

    if zone_name in profiles:
        return profiles[zone_name][hour]

    if facility_type == "Hospital":
        if zone_name == "ICU":
            return .82 + .04 * math.sin(hour * math.pi / 12)
        if zone_name == "Cafeteria":
            return .85 if hour in [8, 9, 13, 14, 19, 20] else .18
        if zone_name == "Reception":
            return .85 if 8 <= hour <= 18 else .25
        if zone_name == "Parking":
            return .80 if 8 <= hour <= 19 else .25

    else:
        if zone_name == "Cafeteria":
            return .90 if hour in [12, 13, 14] else .15
        if zone_name == "Meeting Rooms":
            return .75 if 10 <= hour <= 16 else .10
        if zone_name == "Lobby":
            return .75 if hour in [8, 9, 10, 17, 18, 19] else .20
        if zone_name == "Parking":
            return .85 if hour in [8, 9, 10, 17, 18, 19] else .25
        if zone_name == "Training Room":
            return .80 if 10 <= hour <= 16 else .05
        if zone_name == "Recreation Area":
            return .70 if hour in [12, 13, 14, 17, 18, 19] else .10

    return .30


def event_multiplier(timestamp, facility_type, zone_name):

    hour = timestamp.hour
    weekday = timestamp.weekday()
    multiplier = 1.0

    if facility_type == "Hospital" and weekday < 5:
        if zone_name in ["OPD", "Waiting Area", "Pharmacy"]:
            if 8 <= hour <= 11:
                multiplier *= 1.12

    if facility_type == "Hospital" and zone_name == "Emergency":
        if 17 <= hour <= 21:
            multiplier *= 1.08

    if facility_type == "Tech Park" and weekday < 5:
        if zone_name.startswith("Open Office") and 9 <= hour <= 17:
            multiplier *= 1.05

    if (
        facility_type == "Tech Park"
        and zone_name == "Training Room"
        and weekday in [1, 3]
        and 10 <= hour <= 16
    ):
        multiplier *= 1.20

    return multiplier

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

    target_utilization = base * activity * multiplier

    # Smooth occupancy transitions.
    utilization = (
        0.65 * previous_utilization
        + 0.35 * target_utilization
    )

    utilization += random.gauss(0, 0.025)
    utilization = max(0.02, min(utilization, 0.95))

    # Context-based overcrowding scenarios.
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

    reading = {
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
    }

    # Return actual utilization for the next hour.
    return reading, utilization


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
