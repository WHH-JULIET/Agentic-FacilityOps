
import numpy as np

from services.forecasting.occupancy_forecaster import OccupancyForecaster


class OccupancyHybridForecaster(OccupancyForecaster):

    def predict_next_hour(self, history, target_time):

        if not history:
            return None

        target_hour = target_time.hour
        target_weekday = target_time.weekday()
        target_is_weekend = target_weekday >= 5

        exact_weekday_values = []
        category_values = []

        for record in history:

            timestamp = record["timestamp"]
            occupancy = record["occupancy_count"]

            if timestamp.hour != target_hour:
                continue

            record_is_weekend = timestamp.weekday() >= 5

            if timestamp.weekday() == target_weekday:
                exact_weekday_values.append(occupancy)

            if record_is_weekend == target_is_weekend:
                category_values.append(occupancy)

        exact_recent = exact_weekday_values[-4:]
        category_recent = category_values[-8:]

        exact_prediction = (
            float(np.median(exact_recent))
            if exact_recent else None
        )

        category_prediction = (
            float(np.median(category_recent))
            if category_recent else None
        )

        if exact_prediction is not None and category_prediction is not None:

            prediction = (
                0.70 * exact_prediction
                + 0.30 * category_prediction
            )

        elif exact_prediction is not None:
            prediction = exact_prediction

        elif category_prediction is not None:
            prediction = category_prediction

        else:
            prediction = float(history[-1]["occupancy_count"])

        capacity = history[-1]["capacity"]

        prediction = max(
            0,
            min(prediction, capacity * 1.25)
        )

        return round(prediction, 2)
