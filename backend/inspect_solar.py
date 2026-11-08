
import pandas as pd

FILE_PATH = "data/processed/consolidated_energy.csv"

df = pd.read_csv(FILE_PATH, parse_dates=["Timestamp"])

# Extract hour and month
df["Hour"] = df["Timestamp"].dt.hour
df["Month"] = df["Timestamp"].dt.to_period("M")

# Select negative solar readings
negative = df[df["Solar (MW)"] < 0].copy()

print("\n========== NEGATIVE SOLAR ANALYSIS ==========")

print("Total negative readings:", len(negative))

if not negative.empty:
    print("Minimum solar value:", negative["Solar (MW)"].min())
    print("Maximum negative value:", negative["Solar (MW)"].max())

    print("\nNegative readings by hour:")
    print(negative.groupby("Hour").size().to_string())

    print("\nNegative readings by month:")
    print(negative.groupby("Month").size().to_string())

    print("\nFirst 20 negative readings:")
    print(
        negative[
            ["Timestamp", "Solar (MW)", "Demand (MW)", "Wind (MW)"]
        ].head(20).to_string(index=False)
    )

# Check solar values during night hours
night = df[(df["Hour"] >= 19) | (df["Hour"] <= 5)]

print("\n========== NIGHTTIME SOLAR ==========")
print("Total nighttime records:", len(night))
print("Negative nighttime readings:", (night["Solar (MW)"] < 0).sum())
print("Zero nighttime readings:", (night["Solar (MW)"] == 0).sum())
print("Positive nighttime readings:", (night["Solar (MW)"] > 0).sum())

# Save negative readings separately for investigation
negative.to_csv(
    "data/processed/negative_solar_readings.csv",
    index=False
)

print("\nNegative readings saved for investigation.")
