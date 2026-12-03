
import pandas as pd
import numpy as np

df = pd.read_csv("occupancy_forecast_diagnostics.csv")

df["utilization"] = (
    df["actual"] / df["capacity"]
) * 100

df["normalized_error"] = (
    abs(df["actual"] - df["predicted"])
    / np.maximum(
        (abs(df["actual"]) + abs(df["predicted"])) / 2,
        1
    )
)

df["utilization_band"] = pd.cut(
    df["utilization"],
    bins=[-np.inf, 10, 30, 60, 80, 100, np.inf],
    labels=[
        "Below 10%",
        "10-30%",
        "30-60%",
        "60-80%",
        "80-100%",
        "Above 100%"
    ]
)

print("=" * 80)
print("OCCUPANCY UTILIZATION ERROR ANALYSIS")
print("=" * 80)

print("\nERROR BY UTILIZATION BAND")

result = df.groupby(
    "utilization_band",
    observed=False
).agg(
    samples=("actual", "count"),
    average_actual=("actual", "mean"),
    average_predicted=("predicted", "mean"),
    MAE=("absolute_error", "mean"),
    normalized_error=("normalized_error", "mean")
)

result["accuracy"] = (
    1 - result["normalized_error"]
).clip(lower=0) * 100

print(result.round(2).to_string())

print("\n" + "=" * 80)
print("LOWEST ACCURACY ZONES")
print("=" * 80)

zone_results = df.groupby(
    ["facility_id", "zone_name"]
).agg(
    samples=("actual", "count"),
    average_utilization=("utilization", "mean"),
    MAE=("absolute_error", "mean"),
    normalized_error=("normalized_error", "mean")
)

zone_results["accuracy"] = (
    1 - zone_results["normalized_error"]
).clip(lower=0) * 100

print(
    zone_results.sort_values(
        "accuracy"
    ).round(2).to_string()
)

print("\n" + "=" * 80)
print("UTILIZATION ANALYSIS COMPLETE")
print("=" * 80)
