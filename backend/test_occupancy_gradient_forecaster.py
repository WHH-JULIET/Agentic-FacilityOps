
from services.forecasting.occupancy_gradient_forecaster import (
    OccupancyGradientForecaster
)

from services.forecasting.occupancy_forecaster import (
    OccupancyForecaster
)

from services.forecasting.occupancy_ml_forecaster import (
    OccupancyMLForecaster
)


facilities = [
    {
        "facility_id": "FAC-001",
        "name": "City General Hospital",
        "zones": [
            "Z-H01", "Z-H02", "Z-H03", "Z-H04",
            "Z-H05", "Z-H06", "Z-H07", "Z-H08"
        ]
    },
    {
        "facility_id": "FAC-002",
        "name": "Infy Tech Park",
        "zones": [
            "Z-T01", "Z-T02", "Z-T03", "Z-T04",
            "Z-T05", "Z-T06", "Z-T07", "Z-T08"
        ]
    }
]


seasonal = OccupancyForecaster()
random_forest = OccupancyMLForecaster()
gradient = OccupancyGradientForecaster()

gradient_results = []

try:

    print("=" * 75)
    print("SEASONAL VS RANDOM FOREST VS HIST GRADIENT BOOSTING")
    print("=" * 75)

    for facility in facilities:

        print("\nFACILITY:", facility["name"])
        print("-" * 75)

        for zone_id in facility["zones"]:

            print(f"\nEvaluating {zone_id}...")

            seasonal_result = seasonal.evaluate_zone(
                facility["facility_id"],
                zone_id,
                test_days=14
            )

            rf_result = random_forest.evaluate_zone(
                facility["facility_id"],
                zone_id,
                test_days=14
            )

            gradient_result = gradient.evaluate_zone(
                facility["facility_id"],
                zone_id,
                test_days=14
            )

            if "error" in gradient_result:
                print("Gradient Boosting error:", gradient_result["error"])
                continue

            gradient_results.append(gradient_result)

            print(
                f"Seasonal Accuracy: "
                f"{seasonal_result.get('forecast_accuracy_percentage', 'N/A')}%"
            )

            print(
                f"Random Forest Accuracy: "
                f"{rf_result.get('forecast_accuracy_percentage', 'N/A')}%"
            )

            print(
                f"Hist Gradient Accuracy: "
                f"{gradient_result['forecast_accuracy_percentage']}%"
            )

            print(
                f"Hist Gradient WAPE Accuracy: "
                f"{gradient_result['wape_accuracy_percentage']}%"
            )

            print(
                f"Hist Gradient MAE: "
                f"{gradient_result['mae']} | "
                f"RMSE: {gradient_result['rmse']}"
            )

    print("\n" + "=" * 75)
    print("HIST GRADIENT BOOSTING OVERALL RESULTS")
    print("=" * 75)

    if gradient_results:

        average_accuracy = sum(
            item["forecast_accuracy_percentage"]
            for item in gradient_results
        ) / len(gradient_results)

        average_wape_accuracy = sum(
            item["wape_accuracy_percentage"]
            for item in gradient_results
            if item["wape_accuracy_percentage"] is not None
        ) / sum(
            item["wape_accuracy_percentage"] is not None
            for item in gradient_results
        )

        average_mae = sum(
            item["mae"] for item in gradient_results
        ) / len(gradient_results)

        print("Zones evaluated:", len(gradient_results))
        print(f"Average Accuracy: {average_accuracy:.2f}%")
        print(f"Average WAPE Accuracy: {average_wape_accuracy:.2f}%")
        print(f"Average MAE: {average_mae:.2f}")

        print(
            "Zones achieving 80% target:",
            sum(
                item["forecast_accuracy_percentage"] >= 80
                for item in gradient_results
            )
        )

finally:
    seasonal.close()
    random_forest.close()
    gradient.close()
