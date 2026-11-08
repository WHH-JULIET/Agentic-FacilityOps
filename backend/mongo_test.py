
from pymongo import MongoClient

MONGO_URL = "mongodb://localhost:27017/"

try:
    client = MongoClient(
        MONGO_URL,
        serverSelectionTimeoutMS=5000
    )

    # Test connection
    client.admin.command("ping")

    print("MongoDB connected successfully!")

    # Select database
    db = client["facilityops"]

    print("Database selected:", db.name)

    # Check existing collections
    print("Existing collections:", db.list_collection_names())

    client.close()

except Exception as e:
    print("MongoDB connection failed!")
    print("Error:", e)
