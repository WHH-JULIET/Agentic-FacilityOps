
from services.forecasting.occupancy_ml_forecaster import (
    OccupancyMLForecaster
)

from services.forecasting.occupancy_forecaster import (
    OccupancyForecaster
)


FACILITIES = [
    {
        "facility_id": "FAC-001",
        "facility_name": "City General Hospital",
        "zones": [
            ("Z-H01", "OPD"),
            ("Z-H02", "Emergency"),
            ("Z-H03", "Pharmacy"),
            ("Z-H04", "Waiting Area"),
            ("Z-H05", "ICU"),
            ("Z-H06", "Cafeteria"),
            ("Z-H07", "Reception"),
            ("Z-H08", "Parking")
        ]
    },
    {
        "facility_id": "FAC-002",
        "facility_name": "Infy Tech Park",
        "zones": [
            ("Z-T01", "Open Office Floor 1"),
            ("Z-T02", "Open Office Floor 2"),
            ("Z-T03", "Cafeteria"),
            ("Z-T04", "Meeting Rooms"),
            ("Z-T05", "Lobby"),
            ("Z-T06", "Parking"),
            ("Z-T07", "Training Room"),
            ("Z-T08", "Recreation Area")
        ]
    }
]


def main():

    ml_forecaster = OccupancyMLForecaster()
    seasonal_forecaster = OccupancyForecaster()

    ml_results = []
    seasonal_results = []

    try:

        print("=" * 75)
        print("RANDOM FOREST VS SEASONAL FORECASTING")
        print("=" * 75)

        for facility in FACILITIES:

            print("\nFACILITY:", facility["facility_name"])
            print("-" * 75)

            for zone_id, zone_name in facility["zones"]:

                print(f"\nEvaluating {zone_name}...")

                ml_result = ml_forecaster.evaluate_zone(
                    facility["facility_id"],
                    zone_id,
                    test_days=14
                )

                seasonal_result = seasonal_forecaster.evaluate_zone(
                    facility["facility_id"],
                    zone_id,
                    test_days=14
                )

                if "error" in ml_result:
                    print("Random Forest error:", ml_result["error"])
                    continue

                if "error" in seasonal_result:
                    print("Seasonal error:", seasonal_result["error"])
                    continue

                ml_results.append(ml_result)
                seasonal_results.append(seasonal_result)

                print(
                    f"Random Forest Accuracy: "
                    f"{ml_result['forecast_accuracy_percentage']}%"
                )

                print(
                    f"Random Forest WAPE Accuracy: "
                    f"{ml_result['wape_accuracy_percentage']}%"
                )

                print(
                    f"Seasonal Accuracy: "
                    f"{seasonal_result['forecast_accuracy_percentage']}%"
                )

                print(
                    f"Seasonal WAPE Accuracy: "
                    f"{seasonal_result['wape_accuracy_percentage']}%"
                )

                print(
                    f"Random Forest MAE: {ml_result['mae']} | "
                    f"RMSE: {ml_result['rmse']}"
                )

        print("\n" + "=" * 75)
        print("OVERALL MODEL COMPARISON")
        print("=" * 75)

        if not ml_results:
            print("No valid evaluation results.")
            return

        ml_accuracy = np.mean([
            result["forecast_accuracy_percentage"]
            for result in ml_results
        ])

        seasonal_accuracy = np.mean([
            result["forecast_accuracy_percentage"]
            for result in seasonal_results
        ])

        ml_wape_values = [
            result["wape_accuracy_percentage"]
            for result in ml_results
            if result["wape_accuracy_percentage"] is not None
        ]

        seasonal_wape_values = [
            result["wape_accuracy_percentage"]
            for result in seasonal_results
            if result["wape_accuracy_percentage"] is not None
        ]

        print("Zones evaluated:", len(ml_results))

        print(
            "Random Forest average accuracy:",
            round(float(ml_accuracy), 2), "%"
        )

        print(
            "Seasonal average accuracy:",
            round(float(seasonal_accuracy), 2), "%"
        )

        if ml_wape_values:
            print(
                "Random Forest average WAPE accuracy:",
                round(float(np.mean(ml_wape_values)), 2), "%"
            )

        if seasonal_wape_values:
            print(
                "Seasonal average WAPE accuracy:",
                round(float(np.mean(seasonal_wape_values)), 2), "%"
            )

        print(
            "Random Forest 80% target achieved:",
            ml_accuracy >= 80
        )

        print(
            "Seasonal 80% target achieved:",
            seasonal_accuracy >= 80
        )

        print("=" * 75)

    finally:
        ml_forecaster.close()
        seasonal_forecaster.close()


if __name__ == "__main__":

    import numpy as np

    main()
