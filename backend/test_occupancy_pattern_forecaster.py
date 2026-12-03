
from pymongo import MongoClient, ASCENDING

from services.forecasting.occupancy_pattern_forecaster import (
    OccupancyPatternForecaster
)


def run_tests():

    forecaster = OccupancyPatternForecaster()

    client = MongoClient(
        "mongodb://localhost:27017/"
    )

    db = client["facilityops"]

    facilities_collection = db["occupancy_facilities"]
    zones_collection = db["occupancy_zones"]

    total_accuracy = 0
    total_wape_accuracy = 0
    evaluated_zones = 0

    try:

        print("=" * 70)
        print("WEEKDAY / WEEKEND OCCUPANCY FORECAST EVALUATION")
        print("=" * 70)

        facilities = list(
            facilities_collection.find(
                {},
                {"_id": 0}
            )
        )

        for facility in facilities:

            facility_id = facility["facility_id"]

            print(f"\nFACILITY: {facility_id}")
            print("-" * 70)

            zones = list(
                zones_collection.find(
                    {"facility_id": facility_id},
                    {"_id": 0}
                )
            )

            for zone in zones:

                zone_id = zone["zone_id"]

                zone_name = zone.get(
                    "zone_name",
                    zone_id
                )

                result = forecaster.evaluate_zone(
                    facility_id,
                    zone_id,
                    test_days=14
                )

                if "error" in result:

                    print(
                        f"{zone_name}: {result['error']}"
                    )
                    continue

                accuracy = result[
                    "forecast_accuracy_percentage"
                ]

                wape_accuracy = result[
                    "wape_accuracy_percentage"
                ]

                print(
                    f"{zone_name}: "
                    f"Accuracy={accuracy}% | "
                    f"WAPE Accuracy={wape_accuracy}% | "
                    f"MAE={result['mae']} | "
                    f"RMSE={result['rmse']}"
                )

                total_accuracy += accuracy

                if wape_accuracy is not None:
                    total_wape_accuracy += wape_accuracy

                evaluated_zones += 1

        if evaluated_zones:

            average_accuracy = (
                total_accuracy / evaluated_zones
            )

            average_wape_accuracy = (
                total_wape_accuracy / evaluated_zones
            )

            print("\n" + "=" * 70)
            print("FINAL RESULTS")
            print("=" * 70)

            print(
                f"Zones evaluated: {evaluated_zones}"
            )

            print(
                f"Average zone accuracy: "
                f"{average_accuracy:.2f}%"
            )

            print(
                f"Average WAPE accuracy: "
                f"{average_wape_accuracy:.2f}%"
            )

            print(
                f"80% average target achieved: "
                f"{average_accuracy >= 80}"
            )

    finally:

        forecaster.close()
        client.close()


if __name__ == "__main__":
    run_tests()
