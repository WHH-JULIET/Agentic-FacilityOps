
from pymongo import MongoClient
from datetime import datetime

client = MongoClient("mongodb://localhost:27017/")
db = client["facilityops"]

facilities = db["occupancy_facilities"]
zones = db["occupancy_zones"]
readings = db["occupancy_readings"]

print("=" * 60)
print("OCCUPANCY DATA VALIDATION")
print("=" * 60)

# 1. Collection counts
print("\nCOLLECTION COUNTS")

print("Facilities:", facilities.count_documents({}))
print("Zones:", zones.count_documents({}))
print("Readings:", readings.count_documents({}))

# 2. Facility details
print("\nFACILITY DETAILS")

for item in facilities.find({}, {"_id": 0}):
    print(item)

# 3. Zone details
print("\nZONE DISTRIBUTION")

for item in zones.aggregate([
    {
        "$group": {
            "_id": "$facility_id",
            "total_zones": {"$sum": 1}
        }
    }
]):
    print(item)

# 4. Timestamp range
print("\nTIMESTAMP RANGE")

oldest = readings.find_one(
    {},
    sort=[("timestamp", 1)]
)

latest = readings.find_one(
    {},
    sort=[("timestamp", -1)]
)

print("Oldest:", oldest["timestamp"] if oldest else None)
print("Latest:", latest["timestamp"] if latest else None)

# 5. Overcrowding statistics
print("\nOVERCROWDING")

overcrowded = readings.count_documents({
    "is_overcrowded": True
})

print("Overcrowding readings:", overcrowded)

# 6. Data validation
print("\nDATA QUALITY")

invalid = readings.count_documents({
    "$or": [
        {"occupancy_count": {"$lt": 0}},
        {"capacity": {"$lte": 0}},
        {"utilization_percentage": {"$lt": 0}},
        {"timestamp": {"$exists": False}}
    ]
})

print("Invalid records:", invalid)

# 7. Sample records
print("\nSAMPLE READINGS")

for record in readings.find(
    {},
    {"_id": 0}
).limit(5):
    print(record)

print("\nVALIDATION COMPLETED")

client.close()
