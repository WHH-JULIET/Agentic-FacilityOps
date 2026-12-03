
import numpy as np

from services.forecasting.occupancy_forecaster import (
    OccupancyForecaster
)


class OccupancyDayHourForecaster(OccupancyForecaster):

    def predict_next_hour(self, history, target_time):

        if not history:
            return None

        target_hour = target_time.hour
        target_weekday = target_time.weekday()
        target_is_weekend = target_weekday >= 5

        # Strategy 1: Same weekday and same hour.
        exact_matches = [
            record["occupancy_count"]
            for record in history
            if (
                record["timestamp"].hour == target_hour
                and record["timestamp"].weekday() == target_weekday
            )
        ]

        if len(exact_matches) >= 3:
            prediction = float(np.median(exact_matches))

        else:

            # Strategy 2: Same hour and weekday/weekend category.
            category_matches = [
                record["occupancy_count"]
                for record in history
                if (
                    record["timestamp"].hour == target_hour
                    and (record["timestamp"].weekday() >= 5)
                    == target_is_weekend
                )
            ]

            if category_matches:
                prediction = float(np.median(category_matches))

            else:

                # Strategy 3: Same hour across all days.
                hour_matches = [
                    record["occupancy_count"]
                    for record in history
                    if record["timestamp"].hour == target_hour
                ]

                if hour_matches:
                    prediction = float(np.median(hour_matches))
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
