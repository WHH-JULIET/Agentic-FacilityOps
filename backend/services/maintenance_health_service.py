
from pymongo import MongoClient, DESCENDING


class MaintenanceHealthService:

    def __init__(self):

        self.client = MongoClient(
            "mongodb://localhost:27017/",
            serverSelectionTimeoutMS=5000
        )

        self.db = self.client["facilityops"]

        self.assets = self.db["maintenance_assets"]
        self.readings = self.db["asset_sensor_readings"]


    # =================================================
    # HEALTH STATUS
    # =================================================

    def get_status(self, score):

        if score >= 85:
            return "Healthy"

        elif score >= 70:
            return "Good"

        elif score >= 50:
            return "Warning"

        else:
            return "Critical"


    # =================================================
    # CALCULATE SCORE
    # =================================================

    def calculate_health(self, asset, reading):

        score = 100
        issues = []

        if not reading:
            return {
                "health_score": 0,
                "status": "Unknown",
                "issues": ["No sensor reading available"]
            }

        # ---------------------------------------------
        # TEMPERATURE
        # ---------------------------------------------

        temperature = reading.get("temperature")
        temperature_limit = asset.get("temperature_limit")

        if temperature is not None and temperature_limit:

            ratio = temperature / temperature_limit

            if ratio >= 1:
                score -= 30
                issues.append("Temperature exceeded limit")

            elif ratio >= 0.90:
                score -= 20
                issues.append("Temperature near limit")

            elif ratio >= 0.80:
                score -= 10
                issues.append("Temperature elevated")


        # ---------------------------------------------
        # VIBRATION
        # ---------------------------------------------

        vibration = reading.get("vibration")
        vibration_limit = asset.get("vibration_limit")

        if vibration is not None and vibration_limit:

            ratio = vibration / vibration_limit

            if ratio >= 1:
                score -= 30
                issues.append("Vibration exceeded limit")

            elif ratio >= 0.90:
                score -= 20
                issues.append("Vibration near limit")

            elif ratio >= 0.80:
                score -= 10
                issues.append("Vibration elevated")


        # ---------------------------------------------
        # RUNTIME
        # ---------------------------------------------

        runtime = reading.get("runtime_hours")
        runtime_limit = asset.get("runtime_limit")

        if runtime is not None and runtime_limit:

            ratio = runtime / runtime_limit

            if ratio >= 1:
                score -= 25
                issues.append("Runtime exceeded limit")

            elif ratio >= 0.90:
                score -= 15
                issues.append("Runtime near limit")

            elif ratio >= 0.80:
                score -= 10
                issues.append("High runtime")


        # ---------------------------------------------
        # PRESSURE
        # ---------------------------------------------

        pressure = reading.get("pressure")
        pressure_limit = asset.get("pressure_limit")

        if pressure is not None and pressure_limit:

            ratio = pressure / pressure_limit

            if ratio >= 1:
                score -= 20
                issues.append("Pressure exceeded limit")

            elif ratio < 0.70:
                score -= 15
                issues.append("Pressure below expected range")


        # ---------------------------------------------
        # FINAL SCORE
        # ---------------------------------------------

        score = max(0, min(100, score))

        status = self.get_status(score)

        if not issues:
            issues.append("No threshold violations detected")

        return {
            "health_score": score,
            "status": status,
            "issues": issues
        }


    # =================================================
    # GET HEALTH OF ALL ASSETS
    # =================================================

    def get_all_health(self):

        assets = list(self.assets.find({}, {"_id": 0}))

        results = []

        for asset in assets:

            reading = self.readings.find_one(
                {"asset_id": asset["asset_id"]},
                {"_id": 0},
                sort=[("timestamp", DESCENDING)]
            )

            health = self.calculate_health(asset, reading)

            results.append({
                "asset_id": asset["asset_id"],
                "name": asset["name"],
                "type": asset["type"],
                "location": asset["location"],
                "latest_reading": reading,
                **health
            })

        return results


    # =================================================
    # GET HEALTH OF ONE ASSET
    # =================================================

    def get_asset_health(self, asset_id):

        asset = self.assets.find_one(
            {"asset_id": asset_id},
            {"_id": 0}
        )

        if not asset:
            return None

        reading = self.readings.find_one(
            {"asset_id": asset_id},
            {"_id": 0},
            sort=[("timestamp", DESCENDING)]
        )

        health = self.calculate_health(asset, reading)

        return {
            "asset_id": asset["asset_id"],
            "name": asset["name"],
            "type": asset["type"],
            "location": asset["location"],
            "latest_reading": reading,
            **health
        }


    def close(self):
        self.client.close()
