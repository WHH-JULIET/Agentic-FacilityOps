
import pandas as pd

FILE_PATH = "data/processed/consolidated_energy.csv"

df = pd.read_csv(FILE_PATH, parse_dates=["Timestamp"])

columns = [
    "Demand (MW)",
    "Wind (MW)",
    "Solar (MW)",
    "Total Generation (MW)"
]

# 1. Check negative values
print("\n========== NEGATIVE VALUES ==========")

for col in columns:
    negative = df[df[col] < 0]

    print(f"\n{col}: {len(negative)} negative readings")

    if not negative.empty:
        print(negative[["Timestamp", col]].head(10).to_string(index=False))

# 2. Check zero values
print("\n========== ZERO VALUES ==========")

for col in columns:
    print(f"{col}: {(df[col] == 0).sum()}")

# 3. Find unusually high and low values using IQR
print("\n========== POTENTIAL OUTLIERS ==========")

for col in columns:
    q1 = df[col].quantile(0.25)
    q3 = df[col].quantile(0.75)

    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = df[(df[col] < lower) | (df[col] > upper)]

    print(f"\n{col}")
    print("Lower limit:", round(lower, 2))
    print("Upper limit:", round(upper, 2))
    print("Potential outliers:", len(outliers))

    if not outliers.empty:
        print(outliers[["Timestamp", col]].head(5).to_string(index=False))

# 4. Check timestamp continuity
print("\n========== TIMESTAMP GAPS ==========")

df = df.sort_values("Timestamp")
intervals = df["Timestamp"].diff()

gaps = df[intervals > pd.Timedelta(hours=1)]

print("Missing hourly intervals:", len(gaps))

if not gaps.empty:
    print(gaps[["Timestamp"]].head(10).to_string(index=False))

print("\nInspection completed.")
