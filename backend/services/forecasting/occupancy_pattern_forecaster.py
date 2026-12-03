
import numpy as np

from services.forecasting.occupancy_forecaster import (
    OccupancyForecaster
)


class OccupancyPatternForecaster(OccupancyForecaster):

    def predict_next_hour(self, history, target_time):

        if not history:
            return None

        target_is_weekend = target_time.weekday() >= 5

        matching_values = []

        # Match the same hour and weekday/weekend category
        for record in history:

            timestamp = record["timestamp"]

            same_hour = (
                timestamp.hour == target_time.hour
            )

            is_weekend = timestamp.weekday() >= 5

            same_day_category = (
                is_weekend == target_is_weekend
            )

            if same_hour and same_day_category:

                matching_values.append(
                    record["occupancy_count"]
                )

        # Use historical median
        if matching_values:

            prediction = float(
                np.median(matching_values)
            )

        else:

            prediction = float(
                history[-1]["occupancy_count"]
            )

        # Apply capacity limit
        capacity = history[-1]["capacity"]

        prediction = max(
            0,
            min(prediction, capacity * 1.25)
        )

        return round(prediction, 2)
