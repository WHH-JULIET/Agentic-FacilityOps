
from collections import defaultdict

import numpy as np

from seed_occupancy_data_v2 import (
    FACILITIES,
    generate_dataset
)

from test_occupancy_v2_forecast import (
    predict_weekday_hour
)


# =========================================================
# TARGET TECH PARK ZONES
# =========================================================

TARGET_ZONES = {
    "Z-T03": "Cafeteria",
    "Z-T04": "Meeting Rooms",
    "Z-T07": "Training Room",
    "Z-T08": "Recreation Area"
}


# =========================================================
# ACCURACY AND ERROR CALCULATION
# =========================================================

def calculate_accuracy(actual_values, predicted_values):

    actual = np.array(actual_values, dtype=float)
    predicted = np.array(predicted_values, dtype=float)

    if len(actual) == 0:
        return None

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

    mae = float(
        np.mean(np.abs(actual - predicted))
    )

    return {
        "samples": len(actual),
        "accuracy": round(accuracy, 2),
        "mae": round(mae, 2)
    }


# =========================================================
# ZONE-LEVEL FORECAST DIAGNOSTICS
# =========================================================

def evaluate_zone(records, test_days=14):

    records = sorted(
        records,
        key=lambda record: record["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 24:
        return None

    history = records[:split_index]
    test_records = records[split_index:]

    hourly_errors = defaultdict(
        lambda: {
            "actual": [],
            "predicted": []
        }
    )

    weekday_errors = defaultdict(
        lambda: {
            "actual": [],
            "predicted": []
        }
    )

    event_errors = {
        "normal": {
            "actual": [],
            "predicted": []
        },
        "overcrowded": {
            "actual": [],
            "predicted": []
        }
    }

    overall_actual = []
    overall_predicted = []

    for record in test_records:

        timestamp = record["timestamp"]

        # Forecast before adding the current actual reading.
        prediction = predict_weekday_hour(
            history,
            timestamp
        )

        if prediction is not None:

            actual = record["occupancy_count"]

            overall_actual.append(actual)
            overall_predicted.append(prediction)

            # Hourly analysis
            hourly_errors[timestamp.hour]["actual"].append(
                actual
            )

            hourly_errors[timestamp.hour]["predicted"].append(
                prediction
            )

            # Weekday analysis
            day = timestamp.strftime("%A")

            weekday_errors[day]["actual"].append(
                actual
            )

            weekday_errors[day]["predicted"].append(
                prediction
            )

            # Normal versus overcrowding analysis
            category = (
                "overcrowded"
                if record["is_overcrowded"]
                else "normal"
            )

            event_errors[category]["actual"].append(
                actual
            )

            event_errors[category]["predicted"].append(
                prediction
            )

        # Add actual reading after prediction.
        history.append(record)

    return {
        "overall": calculate_accuracy(
            overall_actual,
            overall_predicted
        ),

        "hourly": {
            hour: calculate_accuracy(
                values["actual"],
                values["predicted"]
            )
            for hour, values in hourly_errors.items()
        },

        "weekday": {
            day: calculate_accuracy(
                values["actual"],
                values["predicted"]
            )
            for day, values in weekday_errors.items()
        },

        "events": {
            category: calculate_accuracy(
                values["actual"],
                values["predicted"]
            )
            for category, values in event_errors.items()
        }
    }


# =========================================================
# PRINT NORMAL VS OVERCROWDING RESULTS
# =========================================================

def print_event_analysis(event_results):

    print("\nNORMAL VS OVERCROWDING ANALYSIS")
    print("-" * 75)

    for category, metrics in event_results.items():

        if metrics is None:
            print(category, ": No samples")
            continue

        print(
            f"{category:<15}"
            f"Accuracy: {metrics['accuracy']}% | "
            f"MAE: {metrics['mae']} | "
            f"Samples: {metrics['samples']}"
        )


# =========================================================
# PRINT HOURLY RESULTS
# =========================================================

def print_hourly_analysis(hourly_results):

    print("\nHOURLY ERROR ANALYSIS")
    print("-" * 75)

    print(
        f"{'Hour':<10}"
        f"{'Accuracy':<15}"
        f"{'MAE':<15}"
        f"{'Samples':<10}"
    )

    for hour in sorted(hourly_results):

        metrics = hourly_results[hour]

        print(
            f"{hour:02d}:00"
            f"{metrics['accuracy']:>12.2f}%"
            f"{metrics['mae']:>14.2f}"
            f"{metrics['samples']:>12}"
        )


# =========================================================
# PRINT WEEKDAY RESULTS
# =========================================================

def print_weekday_analysis(weekday_results):

    print("\nWEEKDAY ERROR ANALYSIS")
    print("-" * 75)

    print(
        f"{'Day':<15}"
        f"{'Accuracy':<15}"
        f"{'MAE':<15}"
        f"{'Samples':<10}"
    )

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    for day in weekday_order:

        if day not in weekday_results:
            continue

        metrics = weekday_results[day]

        print(
            f"{day:<15}"
            f"{metrics['accuracy']:>10.2f}%"
            f"{metrics['mae']:>14.2f}"
            f"{metrics['samples']:>12}"
        )


# =========================================================
# MAIN DIAGNOSTIC
# =========================================================

def main():

    print("=" * 90)
    print("V2 OCCUPANCY FORECAST ERROR DIAGNOSTICS")
    print("=" * 90)

    print("\nGenerating V2 dataset in memory...")

    readings = generate_dataset()

    print("Total readings:", len(readings))
    print("MongoDB: Not accessed")

    grouped = defaultdict(list)

    for record in readings:

        key = (
            record["facility_id"],
            record["zone_id"]
        )

        grouped[key].append(record)

    tech_park = next(
        facility
        for facility in FACILITIES
        if facility["facility_id"] == "FAC-002"
    )

    # Evaluate the four selected zones.
    for zone_id, zone_name in TARGET_ZONES.items():

        print("\n" + "=" * 90)
        print("ZONE:", zone_name)
        print("=" * 90)

        records = grouped[
            (tech_park["facility_id"], zone_id)
        ]

        result = evaluate_zone(
            records,
            test_days=14
        )

        if result is None or result["overall"] is None:

            print("Insufficient evaluation data.")
            continue

        overall = result["overall"]

        print("\nOVERALL")
        print(
            f"Accuracy: {overall['accuracy']}% | "
            f"MAE: {overall['mae']} | "
            f"Samples: {overall['samples']}"
        )

        # Normal versus overcrowding
        print_event_analysis(
            result["events"]
        )

        # Hourly analysis
        print_hourly_analysis(
            result["hourly"]
        )

        # Weekday analysis
        print_weekday_analysis(
            result["weekday"]
        )

    print("\n" + "=" * 90)
    print("DIAGNOSTICS COMPLETED")
    print("No MongoDB records were modified.")
    print("=" * 90)


if __name__ == "__main__":
    main()
