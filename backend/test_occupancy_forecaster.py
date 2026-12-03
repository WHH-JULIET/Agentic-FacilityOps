
from services.forecasting.occupancy_forecaster import OccupancyForecaster


def run_tests():

    forecaster = OccupancyForecaster()

    facility_id = "FAC-001"
    zone_id = "Z-H01"

    print("=" * 60)
    print("OCCUPANCY FORECASTING TEST")
    print("=" * 60)

    # 1. Load historical data
    print("\n1. HISTORICAL DATA")

    history = forecaster.load_zone_history(
        facility_id,
        zone_id
    )

    print("Historical readings:", len(history))

    if history:
        print("First timestamp:", history[0]["timestamp"])
        print("Latest timestamp:", history[-1]["timestamp"])

    # 2. Generate 24-hour forecast
    print("\n2. NEXT 24-HOUR FORECAST")

    result = forecaster.forecast_zone(
        facility_id,
        zone_id,
        forecast_hours=24
    )

    if result:
        print("Forecast hours:", result["forecast_hours"])

        for item in result["forecast"][:5]:
            print(
                item["timestamp"],
                "| Predicted occupancy:",
                item["predicted_occupancy"],
                "| Utilization:",
                item["predicted_utilization_percentage"],
                "%"
            )

        print("Total predictions:", len(result["forecast"]))
    else:
        print("Forecast could not be generated.")

    # 3. Evaluate model
    print("\n3. CHRONOLOGICAL MODEL EVALUATION")

    evaluation = forecaster.evaluate_zone(
        facility_id,
        zone_id,
        test_days=14
    )

    for key, value in evaluation.items():
        print(f"{key}: {value}")

    print("\n" + "=" * 60)
    print("FORECASTING TEST COMPLETED")
    print("=" * 60)

    forecaster.close()


if __name__ == "__main__":
    run_tests()
