
from pymongo import MongoClient
import numpy as np

client = MongoClient("mongodb://localhost:27017/")
db = client["facilityops"]

readings = db["occupancy_readings"]

zones = [
    ("FAC-001", "Z-H01", "Hospital OPD"),
    ("FAC-001", "Z-H06", "Hospital Cafeteria"),
    ("FAC-002", "Z-T01", "Tech Park Office"),
    ("FAC-002", "Z-T04", "Meeting Rooms"),
    ("FAC-002", "Z-T08", "Recreation Area"),
]

print("=" * 65)
print("OCCUPANCY PATTERN DIAGNOSTICS")
print("=" * 65)

for facility_id, zone_id, name in zones:

    records = list(
        readings.find(
            {
                "facility_id": facility_id,
                "zone_id": zone_id
            },
            {
                "_id": 0,
                "timestamp": 1,
                "occupancy_count": 1,
                "capacity": 1,
                "utilization_percentage": 1
            }
        ).sort("timestamp", 1)
    )

    values = np.array(
        [r["occupancy_count"] for r in records],
        dtype=float
    )

    utilization = np.array(
        [r["utilization_percentage"] for r in records],
        dtype=float
    )

    changes = np.abs(np.diff(values))

    print(f"\n{name}")
    print("-" * 50)
    print("Readings:", len(values))
    print("Mean occupancy:", round(np.mean(values), 2))
    print("Standard deviation:", round(np.std(values), 2))
    print("Minimum:", np.min(values))
    print("Maximum:", np.max(values))
    print("Mean absolute hourly change:", round(np.mean(changes), 2))
    print("Utilization standard deviation:", round(np.std(utilization), 2))
    print("Overcrowding readings:", sum(
        r["occupancy_count"] > r["capacity"]
        for r in records
    ))

client.close()
