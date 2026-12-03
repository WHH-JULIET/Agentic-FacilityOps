
from datetime import timedelta
import os

import numpy as np
from pymongo import MongoClient, ASCENDING


class OccupancyForecaster:

    def __init__(self):
        mongo_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017/"
        )

        self.client = MongoClient(mongo_uri)
        self.db = self.client["facilityops"]
        self.readings = self.db["occupancy_readings"]

    # -------------------------------------------------
    # LOAD ZONE HISTORY
    # -------------------------------------------------

    def load_zone_history(self, facility_id, zone_id):

        records = list(
            self.readings.find(
                {
                    "facility_id": facility_id,
                    "zone_id": zone_id
                },
                {
                    "_id": 0,
                    "timestamp": 1,
                    "occupancy_count": 1,
                    "capacity": 1
                }
            ).sort("timestamp", ASCENDING)
        )

        return records

    # -------------------------------------------------
    # SEASONAL FORECAST
    # -------------------------------------------------

    def predict_next_hour(self, history, target_time):

        if not history:
            return None

        values = {
            record["timestamp"]: record["occupancy_count"]
            for record in history
        }

        weekly_values = []
        daily_values = []

        # Same weekday and hour from previous four weeks
        for weeks_ago in range(1, 5):

            previous_time = target_time - timedelta(
                weeks=weeks_ago
            )

            if previous_time in values:
                weekly_values.append(
                    values[previous_time]
                )

        # Same hour from previous seven days
        for days_ago in range(1, 8):

            previous_time = target_time - timedelta(
                days=days_ago
            )

            if previous_time in values:
                daily_values.append(
                    values[previous_time]
                )

        # Weighted seasonal prediction
        if weekly_values and daily_values:

            weekly_prediction = float(
                np.median(weekly_values)
            )

            daily_prediction = float(
                np.median(daily_values)
            )

            prediction = (
                0.70 * weekly_prediction
                + 0.30 * daily_prediction
            )

        elif weekly_values:

            prediction = float(
                np.median(weekly_values)
            )

        elif daily_values:

            prediction = float(
                np.median(daily_values)
            )

        else:

            prediction = float(
                history[-1]["occupancy_count"]
            )

        capacity = history[-1]["capacity"]

        prediction = max(
            0,
            min(prediction, capacity * 1.25)
        )

        return round(prediction, 2)

    # -------------------------------------------------
    # GENERATE FUTURE FORECAST
    # -------------------------------------------------

    def forecast_zone(
        self,
        facility_id,
        zone_id,
        forecast_hours=24
    ):

        history = self.load_zone_history(
            facility_id,
            zone_id
        )

        if len(history) < 24:
            return None

        latest_time = history[-1]["timestamp"]
        capacity = history[-1]["capacity"]

        forecast = []

        for hour in range(1, forecast_hours + 1):

            target_time = (
                latest_time + timedelta(hours=hour)
            )

            prediction = self.predict_next_hour(
                history,
                target_time
            )

            if prediction is None:
                continue

            forecast.append({
                "timestamp": target_time,
                "predicted_occupancy": prediction,
                "capacity": capacity,
                "predicted_utilization_percentage": round(
                    (prediction / capacity) * 100,
                    2
                ),
                "predicted_overcrowded": (
                    prediction > capacity
                )
            })

            # Add prediction to history for recursive forecasting
            history.append({
                "timestamp": target_time,
                "occupancy_count": prediction,
                "capacity": capacity
            })

        return {
            "facility_id": facility_id,
            "zone_id": zone_id,
            "forecast_hours": forecast_hours,
            "forecast": forecast,
            "data_source": "simulated"
        }

    # -------------------------------------------------
    # CHRONOLOGICAL BACKTEST
    # -------------------------------------------------

    def evaluate_zone(
        self,
        facility_id,
        zone_id,
        test_days=14
    ):

        history = self.load_zone_history(
            facility_id,
            zone_id
        )

        required_records = test_days * 24 + 24

        if len(history) < required_records:

            return {
                "error": "Insufficient history for evaluation"
            }

        # Chronological train/test split
        split_index = len(history) - (test_days * 24)

        training_history = history[:split_index]
        test_records = history[split_index:]

        actual_values = []
        predicted_values = []

        for record in test_records:

            prediction = self.predict_next_hour(
                training_history,
                record["timestamp"]
            )

            if prediction is not None:

                predicted_values.append(prediction)

                actual_values.append(
                    record["occupancy_count"]
                )

            # Walk-forward evaluation using actual observations
            training_history.append(record)

        if not actual_values:

            return {
                "error": "No predictions generated"
            }

        actual = np.array(
            actual_values,
            dtype=float
        )

        predicted = np.array(
            predicted_values,
            dtype=float
        )

        # -------------------------------------------------
        # MAE
        # -------------------------------------------------

        mae = float(
            np.mean(np.abs(actual - predicted))
        )

        # -------------------------------------------------
        # RMSE
        # -------------------------------------------------

        rmse = float(
            np.sqrt(
                np.mean((actual - predicted) ** 2)
            )
        )

        # -------------------------------------------------
        # MAPE
        # -------------------------------------------------

        nonzero_mask = actual > 0

        if np.any(nonzero_mask):

            mape = float(
                np.mean(
                    np.abs(
                        (
                            actual[nonzero_mask]
                            - predicted[nonzero_mask]
                        )
                        / actual[nonzero_mask]
                    )
                ) * 100
            )

        else:
            mape = None

        # -------------------------------------------------
        # SYMMETRIC NORMALIZED ACCURACY
        # -------------------------------------------------

        denominator = np.maximum(
            (
                np.abs(actual)
                + np.abs(predicted)
            ) / 2,
            1
        )

        normalized_error = (
            np.abs(actual - predicted)
            / denominator
        )

        accuracy = max(
            0.0,
            (
                1 - float(np.mean(normalized_error))
            ) * 100
        )

        # -------------------------------------------------
        # WAPE
        # -------------------------------------------------

        total_actual = float(
            np.sum(np.abs(actual))
        )

        if total_actual > 0:

            wape = float(
                np.sum(
                    np.abs(actual - predicted)
                ) / total_actual * 100
            )

            wape_accuracy = max(
                0.0,
                100 - wape
            )

        else:

            wape = None
            wape_accuracy = None

        # -------------------------------------------------
        # RESULTS
        # -------------------------------------------------

        return {
            "facility_id": facility_id,
            "zone_id": zone_id,
            "test_days": test_days,
            "test_samples": len(actual_values),

            "mae": round(mae, 2),
            "rmse": round(rmse, 2),

            "mape_percentage": (
                round(mape, 2)
                if mape is not None else None
            ),

            "forecast_accuracy_percentage": round(
                accuracy, 2
            ),

            "accuracy_metric": (
                "1 - mean symmetric normalized absolute error"
            ),

            "target_accuracy_percentage": 80,

            "target_achieved": accuracy >= 80,

            "wape_percentage": (
                round(wape, 2)
                if wape is not None else None
            ),

            "wape_accuracy_percentage": (
                round(wape_accuracy, 2)
                if wape_accuracy is not None else None
            )
        }

    # -------------------------------------------------
    # CLOSE DATABASE CONNECTION
    # -------------------------------------------------

    def close(self):
        self.client.close()
