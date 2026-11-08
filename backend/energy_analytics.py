
import pandas as pd
from pathlib import Path

# =====================================
# 1. LOAD DATASET
# =====================================

INPUT_FILE = Path("data/processed/consolidated_energy.csv")
OUTPUT_DIR = Path("data/processed/analytics")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(INPUT_FILE, parse_dates=["Timestamp"])

df = df.sort_values("Timestamp").reset_index(drop=True)

# =====================================
# 2. DATA QUALITY FLAGS
# =====================================

df["Negative_Solar_Flag"] = df["Solar (MW)"] < 0

df["Zero_Solar_Flag"] = df["Solar (MW)"] == 0

# =====================================
# 3. DAILY ANALYTICS
# =====================================

df["Date"] = df["Timestamp"].dt.date

daily = df.groupby("Date").agg(
    Average_Demand_MW=("Demand (MW)", "mean"),
    Maximum_Demand_MW=("Demand (MW)", "max"),
    Minimum_Demand_MW=("Demand (MW)", "min"),
    Average_Wind_MW=("Wind (MW)", "mean"),
    Average_Solar_MW=("Solar (MW)", "mean"),
    Average_Generation_MW=("Total Generation (MW)", "mean"),
    Negative_Solar_Readings=("Negative_Solar_Flag", "sum")
).reset_index()

# Renewable contribution as a percentage
daily["Renewable_Contribution_Percent"] = (
    (daily["Average_Wind_MW"] + daily["Average_Solar_MW"])
    / daily["Average_Demand_MW"]
) * 100

# =====================================
# 4. HOURLY ANALYTICS
# =====================================

df["Hour"] = df["Timestamp"].dt.hour

hourly = df.groupby("Hour").agg(
    Average_Demand_MW=("Demand (MW)", "mean"),
    Average_Wind_MW=("Wind (MW)", "mean"),
    Average_Solar_MW=("Solar (MW)", "mean")
).reset_index()

# =====================================
# 5. PEAK DEMAND ANALYSIS
# =====================================

peak_demand = df.loc[df["Demand (MW)"].idxmax()]

lowest_demand = df.loc[df["Demand (MW)"].idxmin()]

# =====================================
# 6. PRINT RESULTS
# =====================================

print("\n========== ENERGY ANALYTICS ==========")

print("\nTotal records:", len(df))

print("\n========== DAILY ANALYTICS ==========")
print(daily.head(10).round(2).to_string(index=False))

print("\n========== HOURLY ANALYTICS ==========")
print(hourly.round(2).to_string(index=False))

print("\n========== PEAK DEMAND ==========")
print("Peak demand:", peak_demand["Demand (MW)"], "MW")
print("Peak timestamp:", peak_demand["Timestamp"])

print("\n========== LOWEST DEMAND ==========")
print("Lowest demand:", lowest_demand["Demand (MW)"], "MW")
print("Lowest timestamp:", lowest_demand["Timestamp"])

print("\n========== DATA QUALITY ==========")
print("Negative solar readings:", df["Negative_Solar_Flag"].sum())
print("Zero solar readings:", df["Zero_Solar_Flag"].sum())

# =====================================
# 7. SAVE ANALYTICS
# =====================================

daily.to_csv(OUTPUT_DIR / "daily_analytics.csv", index=False)

hourly.to_csv(OUTPUT_DIR / "hourly_analytics.csv", index=False)

df.to_csv(OUTPUT_DIR / "energy_quality_flags.csv", index=False)

print("\nAnalytics files saved successfully!")
print("Location:", OUTPUT_DIR)
