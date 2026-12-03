
from pymongo import MongoClient

from services.forecasting.occupancy_ml_forecaster import (
    OccupancyMLForecaster
)

from services.forecasting.occupancy_gradient_forecaster import (
    OccupancyGradientForecaster
)


def evaluate_model(model_name, forecaster, facilities, db):

    results = []

    print("\n" + "=" * 85)
    print(model_name.upper())
    print("=" * 85)

    for facility in facilities:

        facility_id = facility["facility_id"]

        print(f"\nFACILITY: {facility_id}")
        print("-" * 85)

        zones = list(
            db["occupancy_zones"].find(
                {"facility_id": facility_id}
            )
        )

        for zone in zones:

            zone_id = zone["zone_id"]
            zone_name = zone.get("zone_name", zone_id)

            result = forecaster.evaluate_zone(
                facility_id,
                zone_id,
                test_days=14
            )

            if "error" in result:
                print(f"{zone_name}: ERROR - {result['error']}")
                continue

            results.append(result)

            print(
                f"{zone_name}: "
                f"Accuracy={result['forecast_accuracy_percentage']:.2f}% | "
                f"WAPE Accuracy={result['wape_accuracy_percentage']:.2f}% | "
                f"MAE={result['mae']:.2f} | "
                f"RMSE={result['rmse']:.2f}"
            )

    if not results:
        print("\nNo successful zone evaluations.")
        return None

    average_accuracy = sum(
        r["forecast_accuracy_percentage"] for r in results
    ) / len(results)

    average_wape = sum(
        r["wape_accuracy_percentage"] for r in results
    ) / len(results)

    average_mae = sum(
        r["mae"] for r in results
    ) / len(results)

    print("\n" + "-" * 85)
    print(f"Successful zones: {len(results)}")
    print(f"Average accuracy: {average_accuracy:.2f}%")
    print(f"Average WAPE accuracy: {average_wape:.2f}%")
    print(f"Average MAE: {average_mae:.2f}")

    return {
        "model": model_name,
        "zones": len(results),
        "accuracy": average_accuracy,
        "wape_accuracy": average_wape,
        "mae": average_mae
    }


def main():

    client = MongoClient("mongodb://localhost:27017/")
    db = client["facilityops"]

    facilities = list(
        db["occupancy_facilities"].find({})
    )

    random_forest = OccupancyMLForecaster()
    gradient_boosting = OccupancyGradientForecaster()

    summaries = []

    try:

        rf_result = evaluate_model(
            "Random Forest Regression",
            random_forest,
            facilities,
            db
        )

        if rf_result:
            summaries.append(rf_result)

        gradient_result = evaluate_model(
            "HistGradientBoosting Regression",
            gradient_boosting,
            facilities,
            db
        )

        if gradient_result:
            summaries.append(gradient_result)

        print("\n" + "=" * 85)
        print("FINAL MODEL COMPARISON")
        print("=" * 85)

        for result in sorted(
            summaries,
            key=lambda item: item["accuracy"],
            reverse=True
        ):

            print(
                f"{result['model']}: "
                f"Accuracy={result['accuracy']:.2f}% | "
                f"WAPE={result['wape_accuracy']:.2f}% | "
                f"MAE={result['mae']:.2f} | "
                f"Zones={result['zones']}"
            )

        print("\nCurrent champion: Weekday/Weekend model = 59.45%")

        if summaries:

            best = max(
                summaries,
                key=lambda item: item["accuracy"]
            )

            print(
                f"Best ML candidate: {best['model']} "
                f"({best['accuracy']:.2f}%)"
            )

            print(
                "80% target:",
                "ACHIEVED"
                if best["accuracy"] >= 80
                else "NOT ACHIEVED"
            )

    finally:

        random_forest.close()
        gradient_boosting.close()
        client.close()


if __name__ == "__main__":
    main()
