
from pymongo import MongoClient

from services.forecasting.occupancy_hybrid_forecaster import (
    OccupancyHybridForecaster
)


def main():

    print("=" * 70)
    print("HYBRID OCCUPANCY FORECAST EVALUATION")
    print("=" * 70)

    forecaster = OccupancyHybridForecaster()

    client = MongoClient("mongodb://localhost:27017/")
    db = client["facilityops"]

    facilities_collection = db["occupancy_facilities"]
    zones_collection = db["occupancy_zones"]

    total_accuracy = []
    total_wape_accuracy = []

    try:

        facilities = list(
            facilities_collection.find({})
        )

        for facility in facilities:

            facility_id = facility["facility_id"]

            print(f"\nFACILITY: {facility_id}")
            print("-" * 70)

            zones = list(
                zones_collection.find(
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

                if not result or "error" in result:
                    print(
                        f"{zone_name}: "
                        f"{result.get('error', 'No evaluation result')}"
                    )
                    continue

                # Use the exact keys returned by evaluate_zone()
                accuracy = result.get(
                    "forecast_accuracy_percentage"
                )

                wape_accuracy = result.get(
                    "wape_accuracy_percentage"
                )

                mae = result.get("mae", 0)
                rmse = result.get("rmse", 0)

                if accuracy is None or wape_accuracy is None:

                    print(
                        f"{zone_name}: Invalid accuracy result"
                    )
                    print(result)
                    continue

                total_accuracy.append(accuracy)
                total_wape_accuracy.append(wape_accuracy)

                print(
                    f"{zone_name}: "
                    f"Accuracy={accuracy:.2f}% | "
                    f"WAPE Accuracy={wape_accuracy:.2f}% | "
                    f"MAE={mae:.2f} | "
                    f"RMSE={rmse:.2f}"
                )

        print("\n" + "=" * 70)
        print("FINAL HYBRID MODEL RESULTS")
        print("=" * 70)

        if total_accuracy:

            average_accuracy = (
                sum(total_accuracy) / len(total_accuracy)
            )

            average_wape = (
                sum(total_wape_accuracy)
                / len(total_wape_accuracy)
            )

            print(f"Zones evaluated: {len(total_accuracy)}")

            print(
                f"Average zone accuracy: "
                f"{average_accuracy:.2f}%"
            )

            print(
                f"Average WAPE accuracy: "
                f"{average_wape:.2f}%"
            )

            print(
                "80% average target achieved:",
                average_accuracy >= 80
            )

        else:

            print("No zones were evaluated.")

    finally:

        forecaster.close()
        client.close()


if __name__ == "__main__":
    main()
