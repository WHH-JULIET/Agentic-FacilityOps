
from pymongo import MongoClient

from services.forecasting.occupancy_dayhour_forecaster import (
    OccupancyDayHourForecaster
)


def main():

    client = MongoClient("mongodb://localhost:27017/")
    db = client["facilityops"]

    forecaster = OccupancyDayHourForecaster()

    all_accuracies = []
    all_wape_accuracies = []

    try:

        print("=" * 75)
        print("DAY-OF-WEEK + HOUR FORECAST EVALUATION")
        print("=" * 75)

        facilities = list(db["occupancy_facilities"].find({}))

        for facility in facilities:

            facility_id = facility["facility_id"]

            print(f"\nFACILITY: {facility_id}")
            print("-" * 75)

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

                accuracy = result["forecast_accuracy_percentage"]
                wape = result["wape_accuracy_percentage"]

                all_accuracies.append(accuracy)
                all_wape_accuracies.append(wape)

                print(
                    f"{zone_name}: "
                    f"Accuracy={accuracy:.2f}% | "
                    f"WAPE Accuracy={wape:.2f}% | "
                    f"MAE={result['mae']:.2f} | "
                    f"RMSE={result['rmse']:.2f}"
                )

        print("\n" + "=" * 75)
        print("OVERALL RESULTS")
        print("=" * 75)

        average_accuracy = sum(all_accuracies) / len(all_accuracies)
        average_wape = sum(all_wape_accuracies) / len(
            all_wape_accuracies
        )

        print(f"Zones evaluated: {len(all_accuracies)}")
        print(f"Average accuracy: {average_accuracy:.2f}%")
        print(f"Average WAPE accuracy: {average_wape:.2f}%")
        print(
            "80% target:",
            "ACHIEVED" if average_accuracy >= 80 else "NOT ACHIEVED"
        )

    finally:
        forecaster.close()
        client.close()


if __name__ == "__main__":
    main()
