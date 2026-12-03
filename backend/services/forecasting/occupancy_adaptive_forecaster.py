
import numpy as np

from services.forecasting.occupancy_forecaster import OccupancyForecaster


class OccupancyAdaptiveForecaster(OccupancyForecaster):
    """
    Adaptive model:
    - Tests multiple historical forecasting strategies using past data.
    - Selects the strategy with the lowest validation error.
    - Uses that strategy to predict the next hour.
    """

    def predict_next_hour(self, history, target_time):

        if len(history) < 48:
            return super().predict_next_hour(history, target_time)

        strategies = {
            "exact_weekday": [],
            "weekday_weekend": [],
            "same_hour": [],
        }

        target_hour = target_time.hour
        target_weekday = target_time.weekday()
        target_is_weekend = target_weekday >= 5

        for record in history:

            timestamp = record["timestamp"]

            if timestamp.hour != target_hour:
                continue

            value = record["occupancy_count"]

            if timestamp.weekday() == target_weekday:
                strategies["exact_weekday"].append(value)

            if (timestamp.weekday() >= 5) == target_is_weekend:
                strategies["weekday_weekend"].append(value)

            strategies["same_hour"].append(value)

        predictions = {}

        if strategies["exact_weekday"]:
            predictions["exact_weekday"] = float(
                np.median(strategies["exact_weekday"][-4:])
            )

        if strategies["weekday_weekend"]:
            predictions["weekday_weekend"] = float(
                np.median(strategies["weekday_weekend"][-8:])
            )

        if strategies["same_hour"]:
            predictions["same_hour"] = float(
                np.median(strategies["same_hour"][-8:])
            )

        if not predictions:
            prediction = float(history[-1]["occupancy_count"])

        else:
            # Select the strategy with the lowest historical
            # one-step-ahead validation error.
            validation_errors = {
                name: []
                for name in predictions
            }

            validation_start = max(24, len(history) - 168)

            for index in range(validation_start, len(history)):

                validation_record = history[index]
                validation_time = validation_record["timestamp"]
                actual = validation_record["occupancy_count"]

                previous_records = history[:index]

                candidates = {
                    "exact_weekday": [],
                    "weekday_weekend": [],
                    "same_hour": [],
                }

                for previous in previous_records:

                    previous_time = previous["timestamp"]

                    if previous_time.hour != validation_time.hour:
                        continue

                    if previous_time.weekday() == validation_time.weekday():
                        candidates["exact_weekday"].append(
                            previous["occupancy_count"]
                        )

                    if (
                        (previous_time.weekday() >= 5)
                        == (validation_time.weekday() >= 5)
                    ):
                        candidates["weekday_weekend"].append(
                            previous["occupancy_count"]
                        )

                    candidates["same_hour"].append(
                        previous["occupancy_count"]
                    )

                for name in validation_errors:

                    values = candidates[name]

                    if not values:
                        continue

                    window = 4 if name == "exact_weekday" else 8

                    predicted = float(
                        np.median(values[-window:])
                    )

                    validation_errors[name].append(
                        abs(actual - predicted)
                    )

            average_errors = {
                name: float(np.mean(errors))
                for name, errors in validation_errors.items()
                if errors
            }

            if average_errors:

                best_strategy = min(
                    average_errors,
                    key=average_errors.get
                )

                prediction = predictions[best_strategy]

            else:

                prediction = float(history[-1]["occupancy_count"])

        capacity = history[-1]["capacity"]

        prediction = max(
            0,
            min(prediction, capacity * 1.25)
        )

        return round(prediction, 2)

