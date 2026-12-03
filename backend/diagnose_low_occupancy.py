
import pandas as pd

df = pd.read_csv("occupancy_forecast_diagnostics.csv")

df["utilization"] = (
    df["actual"] / df["capacity"]
) * 100

# Exclude overcrowding spikes from this analysis.
normal = df[df["utilization"] <= 100].copy()

# Focus on the two weakest utilization bands.
low = normal[normal["utilization"] < 30].copy()

low["prediction_bias"] = (
    low["predicted"] - low["actual"]
)

print("=" * 85)
print("LOW OCCUPANCY PREDICTION BIAS ANALYSIS")
print("=" * 85)

print("\nZONE-LEVEL RESULTS")

zone_results = low.groupby(
    ["facility_id", "zone_name"]
).agg(
    samples=("actual", "count"),
    average_actual=("actual", "mean"),
    average_predicted=("predicted", "mean"),
    MAE=("absolute_error", "mean"),
    average_bias=("prediction_bias", "mean")
)

print(zone_results.round(2).to_string())

print("\n" + "=" * 85)
print("LOW OCCUPANCY ERROR BY HOUR")
print("=" * 85)

hour_results = low.groupby("hour").agg(
    samples=("actual", "count"),
    average_actual=("actual", "mean"),
    average_predicted=("predicted", "mean"),
    MAE=("absolute_error", "mean"),
    average_bias=("prediction_bias", "mean")
)

print(hour_results.round(2).to_string())

print("\n" + "=" * 85)
print("LOW OCCUPANCY ERROR BY WEEKDAY/WEEKEND")
print("=" * 85)

day_results = low.groupby("is_weekend").agg(
    samples=("actual", "count"),
    average_actual=("actual", "mean"),
    average_predicted=("predicted", "mean"),
    MAE=("absolute_error", "mean"),
    average_bias=("prediction_bias", "mean")
)

print(day_results.round(2).to_string())

print("\n" + "=" * 85)
print("PREDICTION DIRECTION")
print("=" * 85)

under = (low["prediction_bias"] < 0).sum()
over = (low["prediction_bias"] > 0).sum()
equal = (low["prediction_bias"] == 0).sum()

print(f"Underpredictions: {under}")
print(f"Overpredictions: {over}")
print(f"Exact predictions: {equal}")
print(f"Total low occupancy samples: {len(low)}")

print("\nDiagnostic complete.")
