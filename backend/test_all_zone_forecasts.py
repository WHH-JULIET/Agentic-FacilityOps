
from services.forecasting.occupancy_forecaster import OccupancyForecaster


def run_tests():

    forecaster = OccupancyForecaster()

    print("=" * 70)
    print("ALL-ZONE OCCUPANCY FORECAST EVALUATION")
    print("=" * 70)

    facilities = list(
        forecaster.db["occupancy_facilities"].find(
            {}, {"_id": 0}
        )
    )

    all_accuracies = []

    for facility in facilities:

        facility_id = facility["facility_id"]

        zones = list(
            forecaster.db["occupancy_zones"].find(
                {"facility_id": facility_id},
                {"_id": 0}
            )
        )

        print("\nFACILITY:", facility["facility_name"])
        print("-" * 70)

        for zone in zones:

            result = forecaster.evaluate_zone(
                facility_id,
                zone["zone_id"],
                test_days=14
            )

            if "error" in result:
                print(zone["zone_name"], ":", result["error"])
                continue

            accuracy = result["forecast_accuracy_percentage"]
            all_accuracies.append(accuracy)

            print(
                 f'{zone["zone_name"]}: '
                 f'Accuracy={accuracy}% | '
                 f'WAPE Accuracy={result["wape_accuracy_percentage"]}% | '
                 f'MAE={result["mae"]} | '
                 f'RMSE={result["rmse"]}'
)

    print("\n" + "=" * 70)

    if all_accuracies:
        average_accuracy = sum(all_accuracies) / len(all_accuracies)

        print("Zones evaluated:", len(all_accuracies))
        print("Average zone accuracy:", round(average_accuracy, 2), "%")
        print("Best zone accuracy:", round(max(all_accuracies), 2), "%")
        print("Lowest zone accuracy:", round(min(all_accuracies), 2), "%")
        print("80% average target achieved:", average_accuracy >= 80)

    print("=" * 70)

    forecaster.close()


if __name__ == "__main__":
    run_tests()
