
from datetime import timedelta
import os

import numpy as np
from pymongo import MongoClient, ASCENDING
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


class OccupancyGradientForecaster:

    def __init__(self):

        mongo_uri = os.getenv(
            "MONGODB_URI",
            "mongodb://localhost:27017/"
        )

        self.client = MongoClient(mongo_uri)
        self.db = self.client["facilityops"]
        self.readings = self.db["occupancy_readings"]

        self.model = HistGradientBoostingRegressor(
            learning_rate=0.06,
            max_iter=200,
            max_leaf_nodes=15,
            l2_regularization=1.0,
            random_state=42
        )

    def load_zone_history(self, facility_id, zone_id):

        return list(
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

    def create_features(self, history, target_time):

        values = {
            record["timestamp"]: float(record["occupancy_count"])
            for record in history
        }

        def get_lag(hours):

            previous_time = target_time - timedelta(hours=hours)

            return values.get(previous_time, np.nan)

        recent_values = [get_lag(i) for i in range(1, 7)]
        daily_values = [get_lag(i) for i in range(1, 25)]
        weekly_values = [get_lag(i) for i in range(1, 169)]

        def safe_mean(items):

            valid = [
                value for value in items
                if not np.isnan(value)
            ]

            return float(np.mean(valid)) if valid else np.nan

        hour = target_time.hour
        weekday = target_time.weekday()

        return [
            hour,
            weekday,
            int(weekday >= 5),

            np.sin(2 * np.pi * hour / 24),
            np.cos(2 * np.pi * hour / 24),

            np.sin(2 * np.pi * weekday / 7),
            np.cos(2 * np.pi * weekday / 7),

            get_lag(1),
            get_lag(2),
            get_lag(3),
            get_lag(6),
            get_lag(12),
            get_lag(24),
            get_lag(48),
            get_lag(168),

            safe_mean(recent_values),
            safe_mean(daily_values),
            safe_mean(weekly_values)
        ]

    def build_training_data(self, history):

        features = []
        targets = []

        for index in range(168, len(history)):

            record = history[index]

            feature_row = self.create_features(
                history[:index],
                record["timestamp"]
            )

            if np.isnan(feature_row).any():
                continue

            features.append(feature_row)

            targets.append(
                float(record["occupancy_count"])
            )

        return (
            np.array(features, dtype=float),
            np.array(targets, dtype=float)
        )

    def predict_next_hour(self, history, target_time):

        feature_row = self.create_features(
            history,
            target_time
        )

        if np.isnan(feature_row).any():
            raise ValueError("Insufficient historical data.")

        prediction = float(
            self.model.predict(
                np.array([feature_row], dtype=float)
            )[0]
        )

        capacity = history[-1]["capacity"]

        return round(
            max(0, min(prediction, capacity * 1.25)),
            2
        )

    def calculate_metrics(self, actual, predicted):

        mae = float(
            mean_absolute_error(actual, predicted)
        )

        rmse = float(
            np.sqrt(
                mean_squared_error(actual, predicted)
            )
        )

        nonzero_mask = actual > 0

        mape = (
            float(
                np.mean(
                    np.abs(
                        (actual[nonzero_mask] -
                         predicted[nonzero_mask]) /
                        actual[nonzero_mask]
                    )
                ) * 100
            )
            if np.any(nonzero_mask)
            else None
        )

        denominator = np.maximum(
            (np.abs(actual) + np.abs(predicted)) / 2,
            1
        )

        normalized_error = (
            np.abs(actual - predicted) / denominator
        )

        accuracy = max(
            0.0,
            (1 - float(np.mean(normalized_error))) * 100
        )

        total_actual = float(np.sum(np.abs(actual)))

        wape = (
            float(
                np.sum(np.abs(actual - predicted)) /
                total_actual * 100
            )
            if total_actual > 0
            else None
        )

        wape_accuracy = (
            max(0.0, 100 - wape)
            if wape is not None
            else None
        )

        return {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape_percentage": (
                round(mape, 2) if mape is not None else None
            ),
            "forecast_accuracy_percentage": round(accuracy, 2),
            "accuracy_metric": (
                "1 - mean symmetric normalized absolute error"
            ),
            "wape_percentage": (
                round(wape, 2) if wape is not None else None
            ),
            "wape_accuracy_percentage": (
                round(wape_accuracy, 2)
                if wape_accuracy is not None else None
            )
        }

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

        test_samples = test_days * 24

        if len(history) < 168 + test_samples:
            return {"error": "Insufficient history"}

        split_index = len(history) - test_samples

        training_history = history[:split_index]
        test_records = history[split_index:]

        X_train, y_train = self.build_training_data(
            training_history
        )

        if len(X_train) == 0:
            return {"error": "No training samples"}

        self.model.fit(X_train, y_train)

        actual_values = []
        predicted_values = []

        for record in test_records:

            prediction = self.predict_next_hour(
                training_history,
                record["timestamp"]
            )

            actual_values.append(
                float(record["occupancy_count"])
            )

            predicted_values.append(prediction)

            training_history.append(record)

        actual = np.array(actual_values, dtype=float)
        predicted = np.array(predicted_values, dtype=float)

        metrics = self.calculate_metrics(
            actual,
            predicted
        )

        return {
            "facility_id": facility_id,
            "zone_id": zone_id,
            "model": "HistGradientBoosting Regression",
            "test_days": test_days,
            "test_samples": len(actual_values),
            "training_samples": len(X_train),
            **metrics,
            "target_accuracy_percentage": 80,
            "target_achieved": (
                metrics["forecast_accuracy_percentage"] >= 80
            )
        }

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

        if len(history) < 168:
            return None

        X_train, y_train = self.build_training_data(history)

        if len(X_train) == 0:
            return None

        self.model.fit(X_train, y_train)

        latest_time = history[-1]["timestamp"]
        capacity = history[-1]["capacity"]

        forecast = []

        for hour in range(1, forecast_hours + 1):

            target_time = latest_time + timedelta(hours=hour)

            prediction = self.predict_next_hour(
                history,
                target_time
            )

            forecast.append({
                "timestamp": target_time,
                "predicted_occupancy": prediction,
                "capacity": capacity,
                "predicted_utilization_percentage": round(
                    prediction / capacity * 100,
                    2
                ),
                "predicted_overcrowded": prediction > capacity
            })

            history.append({
                "timestamp": target_time,
                "occupancy_count": prediction,
                "capacity": capacity
            })

        return {
            "facility_id": facility_id,
            "zone_id": zone_id,
            "model": "HistGradientBoosting Regression",
            "forecast_hours": forecast_hours,
            "forecast": forecast,
            "data_source": "simulated"
        }

    def close(self):
        self.client.close()
