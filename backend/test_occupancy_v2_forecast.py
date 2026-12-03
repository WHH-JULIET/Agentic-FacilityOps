
from datetime import timedelta
from collections import defaultdict

import numpy as np

from seed_occupancy_data_v2 import (
    FACILITIES,
    generate_dataset
)


# =========================================================
# MODEL 1: EXISTING SEASONAL FORECASTER
# =========================================================

def predict_next_hour(history, target_time):

    if not history:
        return None

    values = {
        record["timestamp"]: record["occupancy_count"]
        for record in history
    }

    weekly_values = []
    daily_values = []

    for weeks_ago in range(1, 5):

        previous_time = target_time - timedelta(
            weeks=weeks_ago
        )

        if previous_time in values:
            weekly_values.append(values[previous_time])

    for days_ago in range(1, 8):

        previous_time = target_time - timedelta(
            days=days_ago
        )

        if previous_time in values:
            daily_values.append(values[previous_time])

    if weekly_values:
        prediction = float(np.median(weekly_values))

    elif daily_values:
        prediction = float(np.median(daily_values))

    else:
        prediction = float(history[-1]["occupancy_count"])

    capacity = history[-1]["capacity"]

    prediction = max(
        0,
        min(prediction, capacity * 1.25)
    )

    return round(prediction, 2)


# =========================================================
# MODEL 2: WEEKDAY + HOUR FORECASTER
# =========================================================

def predict_weekday_hour(training_history, target_time):

    matching_values = [
        record["occupancy_count"]
        for record in training_history
        if (
            record["timestamp"].weekday() == target_time.weekday()
            and record["timestamp"].hour == target_time.hour
        )
    ]

    if len(matching_values) >= 2:
        prediction = float(np.median(matching_values))

    else:
        prediction = predict_next_hour(
            training_history,
            target_time
        )

    if prediction is None:
        return None

    capacity = training_history[-1]["capacity"]

    prediction = max(
        0,
        min(prediction, capacity * 1.25)
    )

    return round(prediction, 2)


# =========================================================
# MODEL 4: RECENCY + WEEKDAY/HOUR FORECASTER
# =========================================================

def predict_adaptive(history, target_time):

    if not history:
        return None

    matching_values = [
        record["occupancy_count"]
        for record in history
        if (
            record["timestamp"].weekday() == target_time.weekday()
            and record["timestamp"].hour == target_time.hour
        )
    ]

    if not matching_values:
        return predict_next_hour(history, target_time)

    seasonal_prediction = float(np.median(matching_values))
    recent_occupancy = float(history[-1]["occupancy_count"])

    # Reflect the gradual occupancy transitions in the dataset.
    prediction = (
        0.65 * recent_occupancy
        + 0.35 * seasonal_prediction
    )

    capacity = history[-1]["capacity"]
    prediction = max(0, min(prediction, capacity * 1.25))

    return round(prediction, 2)

# =========================================================
# MODEL 5: PATTERN-AWARE AUTOREGRESSIVE FORECASTER
# =========================================================

def predict_pattern_aware(history, target_time):

    if len(history) < 48:
        return predict_adaptive(history, target_time)

    # Learn the hourly baseline from historical data.
    matching_values = [
        record["occupancy_count"]
        for record in history
        if (
            record["timestamp"].weekday() == target_time.weekday()
            and record["timestamp"].hour == target_time.hour
        )
    ]

    if not matching_values:
        return predict_adaptive(history, target_time)

    baseline = float(np.median(matching_values))

    # Learn the relationship between consecutive readings.
    previous_values = []
    current_values = []

    for previous, current in zip(history[:-1], history[1:]):

        if (
            current["timestamp"] - previous["timestamp"]
        ).total_seconds() == 3600:

            previous_values.append(previous["occupancy_count"])
            current_values.append(current["occupancy_count"])

    if len(previous_values) < 24:
        return predict_adaptive(history, target_time)

    previous_array = np.array(previous_values, dtype=float)
    current_array = np.array(current_values, dtype=float)

    # Estimate autoregressive coefficient using historical data.
    denominator = np.sum(
        (previous_array - np.mean(previous_array)) ** 2
    )

    if denominator > 0:
        alpha = np.sum(
            (previous_array - np.mean(previous_array))
            * (current_array - np.mean(current_array))
        ) / denominator
    else:
        alpha = 0.0

    alpha = float(np.clip(alpha, 0.0, 0.95))

    # Predict using the learned transition and seasonal baseline.
    recent = float(history[-1]["occupancy_count"])

    prediction = (
        alpha * recent
        + (1 - alpha) * baseline
    )

    capacity = history[-1]["capacity"]

    prediction = max(
        0,
        min(prediction, capacity * 1.25)
    )

    return round(prediction, 2)


def evaluate_zone_pattern_aware(records, test_days=14):

    records = sorted(
        records,
        key=lambda r: r["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 48:
        return {"error": "Insufficient history"}

    history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_pattern_aware(
            history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        history.append(record)

    return calculate_metrics(
        actual_values,
        predicted_values
    )

def evaluate_zone_adaptive(records, test_days=14):

    records = sorted(records, key=lambda r: r["timestamp"])

    split_index = len(records) - test_days * 24

    if split_index < 24:
        return {"error": "Insufficient history"}

    history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_adaptive(
            history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        history.append(record)

    return calculate_metrics(actual_values, predicted_values)


# =========================================================
# MODEL 6: ZONE + WEEKDAY/WEEKEND AWARE FORECASTER
# =========================================================

def predict_regime_aware(history, target_time):

    if len(history) < 48:
        return predict_adaptive(history, target_time)

    target_weekend = target_time.weekday() >= 5

    def get_baseline(timestamp):
        values = [
            r["occupancy_count"]
            for r in history
            if (
                r["timestamp"].weekday() == timestamp.weekday()
                and r["timestamp"].hour == timestamp.hour
            )
        ]

        if len(values) >= 2:
            return float(np.median(values))

        return None

    target_baseline = get_baseline(target_time)

    if target_baseline is None:
        return predict_adaptive(history, target_time)

    previous_time = target_time - timedelta(hours=1)
    previous_baseline = get_baseline(previous_time)

    if previous_baseline is None:
        return predict_adaptive(history, target_time)

    # Learn persistence from historical residuals.
    residual_previous = []
    residual_current = []

    for previous, current in zip(history[:-1], history[1:]):

        previous_timestamp = previous["timestamp"]
        current_timestamp = current["timestamp"]

        if (
            current_timestamp - previous_timestamp
        ).total_seconds() != 3600:
            continue

        if (current_timestamp.weekday() >= 5) != target_weekend:
            continue

        baseline_previous = get_baseline(previous_timestamp)
        baseline_current = get_baseline(current_timestamp)

        if baseline_previous is None or baseline_current is None:
            continue

        residual_previous.append(
            previous["occupancy_count"] - baseline_previous
        )

        residual_current.append(
            current["occupancy_count"] - baseline_current
        )

    if len(residual_previous) < 24:
        return predict_adaptive(history, target_time)

    x = np.array(residual_previous, dtype=float)
    y = np.array(residual_current, dtype=float)

    denominator = float(np.sum(x ** 2))

    if denominator > 0:
        alpha = float(np.sum(x * y) / denominator)
    else:
        alpha = 0.0

    alpha = float(np.clip(alpha, 0.0, 0.95))

    # Forecast the next occupancy deviation from its baseline.
    recent_occupancy = float(history[-1]["occupancy_count"])

    prediction = (
        target_baseline
        + alpha * (recent_occupancy - previous_baseline)
    )

    capacity = history[-1]["capacity"]

    prediction = max(
        0,
        min(prediction, capacity * 1.25)
    )

    return round(prediction, 2)


def evaluate_zone_regime_aware(records, test_days=14):

    records = sorted(
        records,
        key=lambda r: r["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 48:
        return {"error": "Insufficient history"}

    history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_regime_aware(
            history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        history.append(record)

    return calculate_metrics(
        actual_values,
        predicted_values
    )


# =========================================================
# MODEL 3: HYBRID FORECASTER
# =========================================================

def predict_hybrid(history, target_time):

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

    if (
        exact_prediction is not None
        and category_prediction is not None
    ):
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


# =========================================================
# COMMON ACCURACY CALCULATION
# =========================================================

def calculate_metrics(actual_values, predicted_values):

    actual = np.array(actual_values, dtype=float)
    predicted = np.array(predicted_values, dtype=float)

    if len(actual) == 0:
        return {"error": "No predictions generated"}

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

    rmse = float(
        np.sqrt(np.mean((actual - predicted) ** 2))
    )

    total_actual = float(np.sum(np.abs(actual)))

    wape = (
        float(np.sum(np.abs(actual - predicted)))
        / total_actual * 100
        if total_actual > 0 else None
    )

    return {
        "samples": len(actual),
        "accuracy": round(accuracy, 2),
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "wape_accuracy": (
            round(max(0, 100 - wape), 2)
            if wape is not None else None
        )
    }


# =========================================================
# EVALUATE SEASONAL MODEL
# =========================================================

def evaluate_zone(records, test_days=14):

    records = sorted(
        records,
        key=lambda record: record["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 24:
        return {"error": "Insufficient history"}

    training_history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_next_hour(
            training_history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        training_history.append(record)

    return calculate_metrics(
        actual_values,
        predicted_values
    )


# =========================================================
# EVALUATE WEEKDAY + HOUR MODEL
# =========================================================

def evaluate_zone_weekday_hour(records, test_days=14):

    records = sorted(
        records,
        key=lambda record: record["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 24:
        return {"error": "Insufficient history"}

    training_history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_weekday_hour(
            training_history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        training_history.append(record)

    return calculate_metrics(
        actual_values,
        predicted_values
    )

# =========================================================
# EVALUATE MODEL 3: HYBRID FORECASTER
# =========================================================

def evaluate_zone_hybrid(records, test_days=14):

    records = sorted(
        records,
        key=lambda record: record["timestamp"]
    )

    split_index = len(records) - test_days * 24

    if split_index < 24:
        return {"error": "Insufficient history"}

    history = records[:split_index]
    test_records = records[split_index:]

    actual_values = []
    predicted_values = []

    for record in test_records:

        prediction = predict_hybrid(
            history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        history.append(record)

    return calculate_metrics(
        actual_values,
        predicted_values
    )


# =========================================================
# ZONE-WISE MODEL SELECTION
# =========================================================

def evaluate_zone_selected(records, validation_days=14, test_days=14):

    records = sorted(
        records,
        key=lambda r: r["timestamp"]
    )

    test_start = len(records) - test_days * 24
    validation_start = test_start - validation_days * 24

    if validation_start < 24:
        return {"error": "Insufficient history"}

    training = records[:validation_start]
    validation = records[validation_start:test_start]
    test = records[test_start:]

    model_functions = {
        "Seasonal": predict_next_hour,
        "Weekday + Hour": predict_weekday_hour,
        "Hybrid": predict_hybrid,
        "Adaptive": predict_adaptive,
        "Pattern-Aware": predict_pattern_aware,
        "Regime-Aware": predict_regime_aware
    }

    validation_scores = {}

    # Select model using validation data only.
    for model_name, predictor in model_functions.items():

        history = list(training)
        actual_values = []
        predicted_values = []

        for record in validation:

            prediction = predictor(
                history,
                record["timestamp"]
            )

            if prediction is not None:
                actual_values.append(record["occupancy_count"])
                predicted_values.append(prediction)

            history.append(record)

        validation_scores[model_name] = calculate_metrics(
            actual_values,
            predicted_values
        )["accuracy"]

    selected_model = max(
        validation_scores,
        key=validation_scores.get
    )

    # Evaluate the selected model on untouched test data.
    predictor = model_functions[selected_model]
    history = list(records[:test_start])

    actual_values = []
    predicted_values = []

    for record in test:

        prediction = predictor(
            history,
            record["timestamp"]
        )

        if prediction is not None:
            actual_values.append(record["occupancy_count"])
            predicted_values.append(prediction)

        history.append(record)

    result = calculate_metrics(
        actual_values,
        predicted_values
    )

    result["selected_model"] = selected_model
    result["validation_accuracy"] = round(
        validation_scores[selected_model], 2
    )

    return result


# =========================================================
# MAIN COMPARISON
# =========================================================

def main():

    print("=" * 90)
    print("OCCUPANCY V2 - FOUR FORECAST MODEL COMPARISON")
    print("=" * 90)

    print("\nGenerating V2 dataset in memory...")

    readings = generate_dataset()

    print("Total readings:", len(readings))
    print("MongoDB: Not accessed")

    grouped = defaultdict(list)

    for reading in readings:
        key = (
        reading["facility_id"],
        reading["zone_id"]
    )
        grouped[key].append(reading)

    model_accuracies = {
    "Seasonal": [],
    "Weekday + Hour": [],
    "Hybrid": [],
    "Adaptive": [],
    "Pattern-Aware": [],
    "Regime-Aware": [],
    "Zone Selected": []
}
    for facility in FACILITIES:

        facility_id = facility["facility_id"]

        print("\nFACILITY:", facility["facility_name"])
        print("-" * 90)

        for zone_id, zone_name, capacity, base in facility["zones"]:

            records = grouped[
                (facility_id, zone_id)
            ]

            seasonal_result = evaluate_zone(
                records,
                test_days=14
            )

            selected_result = evaluate_zone_selected(records)

            weekday_result = evaluate_zone_weekday_hour(
                records,
                test_days=14
            )

           
            hybrid_result = evaluate_zone_hybrid(
                records,
                test_days=14
            )

            adaptive_result = evaluate_zone_adaptive(
                records,
                test_days=14
            )

            pattern_result = evaluate_zone_pattern_aware(
            records,
            test_days=14
            )

            results = {
                "Seasonal": seasonal_result,
                "Weekday + Hour": weekday_result,
                "Hybrid": hybrid_result,
                "Adaptive": adaptive_result,
                "Pattern-Aware": pattern_result,
                "Zone Selected": selected_result,
                "Regime-Aware": evaluate_zone_regime_aware(records)
            }

            if any(
                not result or "error" in result
                for result in results.values()
            ):
                print(f"\n{zone_name}: Evaluation error")
                continue

            print(f"\n{zone_name}")

            for model_name, result in results.items():

                accuracy = result["accuracy"]

                model_accuracies[model_name].append(accuracy)

                model_accuracies["Regime-Aware"].append(
                results["Regime-Aware"]["accuracy"]
                )
                
                print(
                    f"  {model_name:<20}"
                    f" Accuracy: {accuracy:>6.2f}%"
                    f" | MAE: {result['mae']}"
                    f" | RMSE: {result['rmse']}"
                )

                if model_name == "Zone Selected":
                    print(
                        f"    Selected model: {result['selected_model']}"
                        f" | Validation: {result['validation_accuracy']}%"
                    )

    print("\n" + "=" * 90)
    print("OVERALL MODEL COMPARISON")
    print("=" * 90)

    averages = {}

    for model_name, accuracies in model_accuracies.items():

        if accuracies:
            average = sum(accuracies) / len(accuracies)
            averages[model_name] = average

            print(
                f"{model_name:<20}: "
                f"{average:.2f}%"
            )

    if averages:

        best_model = max(
            averages,
            key=averages.get
        )

        best_accuracy = averages[best_model]

        print("\nBest model:", best_model)
        print(
            "Best average accuracy:",
            round(best_accuracy, 2),
            "%"
        )

        print(
            "80% target achieved:",
            best_accuracy >= 80
        )

        print(
            "Zones evaluated:",
            min(
                len(values)
                for values in model_accuracies.values()
            )
        )

    else:
        print("No zones could be evaluated.")

    print("\nEvaluation completed.")
    print("Existing MongoDB data was not modified.")


if __name__ == "__main__":
    main()