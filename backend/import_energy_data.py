
import pandas as pd
from pymongo import MongoClient, UpdateOne
from pathlib import Path

# -----------------------------
# CONFIGURATION
# -----------------------------

MONGO_URL = "mongodb://localhost:27017/"
DATABASE_NAME = "facilityops"

BASE_DIR = Path(__file__).resolve().parent

READINGS_FILE = BASE_DIR / "data/processed/consolidated_energy.csv"
ANOMALIES_FILE = BASE_DIR / "data/processed/anomalies/detected_anomalies.csv"
EVENTS_FILE = BASE_DIR / "data/processed/anomalies/anomaly_events.csv"


# -----------------------------
# DATA CLEANING
# -----------------------------

def clean_value(value):
    """Convert Pandas values into MongoDB-compatible Python values."""

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def load_csv(file_path, date_columns):
    """Read CSV and convert timestamp columns."""

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    df = pd.read_csv(file_path)

    for column in date_columns:
        if column not in df.columns:
            raise ValueError(
                f"Missing column '{column}' in {file_path.name}. "
                f"Available columns: {list(df.columns)}"
            )

        df[column] = pd.to_datetime(
            df[column],
            errors="coerce"
        )

        if df[column].isna().any():
            raise ValueError(
                f"Invalid timestamps found in {file_path.name}, column {column}"
            )

    records = []

    for row in df.to_dict(orient="records"):
        document = {
            key: clean_value(value)
            for key, value in row.items()
        }
        records.append(document)

    return records


# -----------------------------
# MONGODB IMPORT
# -----------------------------

def import_records(collection, records, key_fields):
    """Upsert records so rerunning the script won't create duplicates."""

    if not records:
        print(f"No records to import into {collection.name}")
        return

    operations = []

    for record in records:
        filter_query = {
            key: record[key]
            for key in key_fields
        }

        operations.append(
            UpdateOne(
                filter_query,
                {"$set": record},
                upsert=True
            )
        )

    result = collection.bulk_write(operations, ordered=False)

    print(f"\nCollection: {collection.name}")
    print("Records processed:", len(records))
    print("New records:", result.upserted_count)
    print("Updated records:", result.modified_count)
    print("Total records now:", collection.count_documents({}))


# -----------------------------
# MAIN
# -----------------------------

def main():

    client = MongoClient(
        MONGO_URL,
        serverSelectionTimeoutMS=5000
    )

    try:
        client.admin.command("ping")
        print("MongoDB connection successful!")

        db = client[DATABASE_NAME]

        # Create collections
        readings = db["energy_readings"]
        anomalies = db["energy_anomalies"]
        events = db["anomaly_events"]

        # Unique indexes prevent duplicate records
        readings.create_index("Timestamp", unique=True)
        anomalies.create_index("Timestamp", unique=True)
        events.create_index(
            [("Start_Time", 1), ("End_Time", 1)],
            unique=True
        )

        print("\nLoading energy readings...")
        reading_records = load_csv(
            READINGS_FILE,
            ["Timestamp"]
        )

        print("Loading detected anomalies...")
        anomaly_records = load_csv(
            ANOMALIES_FILE,
            ["Timestamp"]
        )

        print("Loading anomaly events...")
        event_records = load_csv(
            EVENTS_FILE,
            ["Start_Time", "End_Time"]
        )

        # Import into MongoDB
        import_records(
            readings,
            reading_records,
            ["Timestamp"]
        )

        import_records(
            anomalies,
            anomaly_records,
            ["Timestamp"]
        )

        import_records(
            events,
            event_records,
            ["Start_Time", "End_Time"]
        )

        print("\n========== IMPORT SUMMARY ==========")
        print("Energy readings:", readings.count_documents({}))
        print("Energy anomalies:", anomalies.count_documents({}))
        print("Anomaly events:", events.count_documents({}))
        print("====================================")

        print("\nEnergy data imported successfully!")

    finally:
        client.close()


if __name__ == "__main__":
    main()
