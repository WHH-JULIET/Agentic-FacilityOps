
import numpy as np
import pandas as pd

from pymongo import MongoClient, ASCENDING

from services.forecasting.occupancy_pattern_forecaster import (
    OccupancyPatternForecaster
)


def calculate_accuracy(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    denominator = np.maximum(
        (np.abs(actual) + np.abs(predicted)) / 2,
        1
    )

    normalized_error = (
        np.abs(actual - predicted) / denominator
    )

    return max(
        0.0,
        (1 - np.mean(normalized_error)) * 100
    )


def main():

    print("=" * 80)
    print("OCCUPANCY FORECAST ERROR DIAGNOSTICS")
    print("=" * 80)

    client = MongoClient("mongodb://localhost:27017/")
    db = client["facilityops"]

    readings = db["occupancy_readings"]
    facilities = db["occupancy_facilities"]
    zones = db["occupancy_zones"]

    forecaster = OccupancyPatternForecaster()

    diagnostic_rows = []

    try:

        facility_records = list(facilities.find({}))

        for facility in facility_records:

            facility_id = facility["facility_id"]

            print(f"\nFACILITY: {facility_id}")
            print("-" * 80)

            zone_records = list(
                zones.find({"facility_id": facility_id})
            )

            for zone in zone_records:

                zone_id = zone["zone_id"]
                zone_name = zone.get("zone_name", zone_id)

                history = list(
                    readings.find(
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

                if len(history) < 14 * 24 + 24:
                    print(f"{zone_name}: Insufficient history")
                    continue

                split_index = len(history) - (14 * 24)

                training_history = history[:split_index]
                test_records = history[split_index:]

                for record in test_records:

                    prediction = forecaster.predict_next_hour(
                        training_history,
                        record["timestamp"]
                    )

                    actual = record["occupancy_count"]
                    capacity = record["capacity"]

                    if prediction is not None:

                        error = abs(actual - prediction)

                        diagnostic_rows.append({
                            "facility_id": facility_id,
                            "zone_id": zone_id,
                            "zone_name": zone_name,
                            "timestamp": record["timestamp"],
                            "hour": record["timestamp"].hour,
                            "weekday": record["timestamp"].strftime("%A"),
                            "is_weekend": (
                                record["timestamp"].weekday() >= 5
                            ),
                            "actual": actual,
                            "predicted": prediction,
                            "absolute_error": error,
                            "is_overcrowded": actual > capacity,
                            "capacity": capacity
                        })

                    # Walk-forward evaluation using actual observations
                    training_history.append(record)

        if not diagnostic_rows:
            print("\nNo diagnostic records generated.")
            return

        df = pd.DataFrame(diagnostic_rows)

        # -------------------------------------------------
        # OVERALL RESULTS
        # -------------------------------------------------

        overall_accuracy = calculate_accuracy(
            df["actual"],
            df["predicted"]
        )

        overall_mae = float(
            df["absolute_error"].mean()
        )

        print("\n" + "=" * 80)
        print("OVERALL DIAGNOSTIC RESULTS")
        print("=" * 80)

        print(f"Test samples: {len(df)}")
        print(f"Accuracy: {overall_accuracy:.2f}%")
        print(f"MAE: {overall_mae:.2f}")
        print(
            "Overcrowding samples:",
            int(df["is_overcrowded"].sum())
        )

        # -------------------------------------------------
        # ERROR BY HOUR
        # -------------------------------------------------

        print("\n" + "=" * 80)
        print("ERROR BY HOUR")
        print("=" * 80)

        hourly = df.groupby("hour").agg(
            samples=("actual", "count"),
            MAE=("absolute_error", "mean")
        )

        print(hourly.round(2).to_string())

        # -------------------------------------------------
        # ERROR BY WEEKDAY
        # -------------------------------------------------

        print("\n" + "=" * 80)
        print("ERROR BY WEEKDAY")
        print("=" * 80)

        weekday = df.groupby("weekday").agg(
            samples=("actual", "count"),
            MAE=("absolute_error", "mean")
        )

        print(weekday.round(2).to_string())

        # -------------------------------------------------
        # WEEKDAY VS WEEKEND
        # -------------------------------------------------

        print("\n" + "=" * 80)
        print("WEEKDAY VS WEEKEND")
        print("=" * 80)

        weekend = df.groupby("is_weekend").agg(
            samples=("actual", "count"),
            MAE=("absolute_error", "mean")
        )

        print(weekend.round(2).to_string())

        # -------------------------------------------------
        # OVERCROWDING VS NORMAL
        # -------------------------------------------------

        print("\n" + "=" * 80)
        print("OVERCROWDING VS NORMAL READINGS")
        print("=" * 80)

        overcrowding = df.groupby("is_overcrowded").agg(
            samples=("actual", "count"),
            MAE=("absolute_error", "mean")
        )

        print(overcrowding.round(2).to_string())

        # -------------------------------------------------
        # ZONE-LEVEL RESULTS
        # -------------------------------------------------

        print("\n" + "=" * 80)
        print("ZONE-LEVEL DIAGNOSTICS")
        print("=" * 80)

        zone_results = []

        for (facility_id, zone_id, zone_name), group in df.groupby(
            ["facility_id", "zone_id", "zone_name"]
        ):

            accuracy = calculate_accuracy(
                group["actual"],
                group["predicted"]
            )

            zone_results.append({
                "facility": facility_id,
                "zone": zone_name,
                "accuracy": accuracy,
                "MAE": group["absolute_error"].mean(),
                "samples": len(group)
            })

        zone_df = pd.DataFrame(zone_results)

        print(
            zone_df.sort_values(
                "accuracy",
                ascending=False
            ).round(2).to_string(index=False)
        )

        # -------------------------------------------------
        # SAVE REPORT
        # -------------------------------------------------

        output_file = "occupancy_forecast_diagnostics.csv"

        df.to_csv(output_file, index=False)

        print("\n" + "=" * 80)
        print("DIAGNOSTIC REPORT SAVED")
        print("=" * 80)

        print(f"File: {output_file}")

    finally:

        forecaster.close()
        client.close()


if __name__ == "__main__":
    main()
