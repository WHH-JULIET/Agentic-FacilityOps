from datetime import datetime, timedelta
import random

from pymongo import MongoClient


# =====================================================
# MONGODB CONNECTION
# =====================================================

client = MongoClient("mongodb://localhost:27017/")

db = client["facilityops"]

assets_collection = db["maintenance_assets"]
sensor_collection = db["asset_sensor_readings"]


# =====================================================
# SAMPLE ASSETS
# =====================================================

assets = [
    {
        "asset_id": "AST-001",
        "name": "HVAC Motor",
        "type": "Motor",
        "location": "Building A - HVAC Room",
        "status": "Active",
        "temperature_limit": 80,
        "vibration_limit": 7,
        "runtime_limit": 5000,
        "pressure_limit": None,
    },
    {
        "asset_id": "AST-002",
        "name": "Water Pump",
        "type": "Pump",
        "location": "Building A - Pump Room",
        "status": "Active",
        "temperature_limit": 75,
        "vibration_limit": 6,
        "runtime_limit": 4500,
        "pressure_limit": 10,
    },
    {
        "asset_id": "AST-003",
        "name": "Air Compressor",
        "type": "Compressor",
        "location": "Building B - Utility Room",
        "status": "Active",
        "temperature_limit": 90,
        "vibration_limit": 8,
        "runtime_limit": 6000,
        "pressure_limit": 12,
    },
    {
        "asset_id": "AST-004",
        "name": "Cooling Unit",
        "type": "Cooling",
        "location": "Building B - Cooling Room",
        "status": "Active",
        "temperature_limit": 70,
        "vibration_limit": 5,
        "runtime_limit": 4000,
        "pressure_limit": None,
    },
    {
        "asset_id": "AST-005",
        "name": "Backup Generator",
        "type": "Generator",
        "location": "Building A - Generator Room",
        "status": "Active",
        "temperature_limit": 100,
        "vibration_limit": 9,
        "runtime_limit": 8000,
        "pressure_limit": None,
    },
]


# =====================================================
# SENSOR DATA GENERATION
# =====================================================

def generate_sensor_readings(asset):

    readings = []

    # Create 20 simulated historical readings per asset
    for i in range(20):

        timestamp = datetime.now() - timedelta(hours=i)

        # Make AST-002 and AST-004 show concerning patterns
        if asset["asset_id"] == "AST-002":
            temperature = random.uniform(65, 85)
            vibration = random.uniform(3, 8)
            runtime = random.randint(3500, 4800)
            pressure = random.uniform(7, 13)

        elif asset["asset_id"] == "AST-004":
            temperature = random.uniform(55, 78)
            vibration = random.uniform(2, 6)
            runtime = random.randint(3000, 4500)
            pressure = None

        else:
            temperature = random.uniform(
                35, asset["temperature_limit"] - 5
            )
            vibration = random.uniform(
                1, asset["vibration_limit"] - 1
            )
            runtime = random.randint(
                1000, asset["runtime_limit"]
            )
            pressure = (
                random.uniform(5, asset["pressure_limit"])
                if asset["pressure_limit"] is not None
                else None
            )

        reading = {
            "asset_id": asset["asset_id"],
            "timestamp": timestamp,
            "temperature": round(temperature, 2),
            "vibration": round(vibration, 2),
            "runtime_hours": runtime,
            "pressure": (
                round(pressure, 2)
                if pressure is not None
                else None
            ),
            "data_source": "simulated",
        }

        readings.append(reading)

    return readings


# =====================================================
# INSERT ASSETS
# =====================================================

assets_collection.delete_many({})
sensor_collection.delete_many({})

assets_collection.insert_many(assets)

all_readings = []

for asset in assets:
    all_readings.extend(generate_sensor_readings(asset))

sensor_collection.insert_many(all_readings)


# =====================================================
# RESULT
# =====================================================

print("MAINTENANCE DATA INSERTED SUCCESSFULLY")

print("Total Assets:", assets_collection.count_documents({}))
print("Total Sensor Readings:", sensor_collection.count_documents({}))

client.close()