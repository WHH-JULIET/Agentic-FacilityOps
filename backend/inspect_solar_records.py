
import pandas as pd

df = pd.read_csv(
    "data/processed/consolidated_energy.csv",
    parse_dates=["Timestamp"]
)

# 1. Inspect selected hours across the first three days
print("\n========== SELECTED HOURLY RECORDS ==========")

sample = df[
    (df["Timestamp"].dt.date.astype(str).isin([
        "2024-01-01",
        "2024-01-02",
        "2024-01-03"
    ]))
    &
    (df["Timestamp"].dt.hour.isin([0, 6, 12, 18, 20, 23]))
]

print(
    sample[
        ["Timestamp", "Demand (MW)", "Wind (MW)", "Solar (MW)"]
    ].to_string(index=False)
)

# 2. Investigate repeated maximum solar values
print("\n========== REPEATED MAXIMUM VALUES ==========")

maximum = df["Solar (MW)"].max()

matching = df[df["Solar (MW)"] == maximum]

print("Maximum solar value:", maximum)
print("Number of occurrences:", len(matching))

print(
    matching[
        ["Timestamp", "Solar (MW)"]
    ].head(20).to_string(index=False)
)

# 3. Check solar values during nighttime
print("\n========== NIGHTTIME SOLAR SAMPLE ==========")

night = df[
    (df["Timestamp"].dt.hour >= 19)
    | (df["Timestamp"].dt.hour <= 5)
]

print(
    night[
        ["Timestamp", "Solar (MW)"]
    ].head(30).to_string(index=False)
)

print("\nInspection completed.")
