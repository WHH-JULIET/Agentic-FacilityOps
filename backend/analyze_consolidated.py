
import pandas as pd
from pathlib import Path

FILE_PATH = Path(
    "data/raw/india_grid_energy/January 2024- June 2025.xlsx"
)

# Load the Report sheet
df = pd.read_excel(FILE_PATH, sheet_name="Report")

# Convert timestamp
df["Timestamp"] = pd.to_datetime(
    df["Timestamp"],
    format="%d-%m-%Y %H:%M:%S",
    errors="coerce"
)

# Remove invalid timestamps
df = df.dropna(subset=["Timestamp"])

# Sort records
df = df.sort_values("Timestamp")

# Convert measurement columns to numeric
columns = [
    "Demand (MW)",
    "Wind (MW)",
    "Solar (MW)",
    "Total Generation (MW)"
]

for col in columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

print("\n========== DATASET SUMMARY ==========")
print("Total rows:", len(df))
print("Start date:", df["Timestamp"].min())
print("End date:", df["Timestamp"].max())
print("Missing values:\n", df.isnull().sum())

print("\n========== DUPLICATE CHECK ==========")
print("Duplicate timestamps:", df["Timestamp"].duplicated().sum())

print("\n========== STATISTICAL SUMMARY ==========")
print(df[columns].describe().round(2))

print("\n========== HOURLY INTERVAL CHECK ==========")
print(df["Timestamp"].diff().value_counts().head())

# Save cleaned dataset
output_path = Path("data/processed/consolidated_energy.csv")
output_path.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(output_path, index=False)

print("\nCleaned dataset saved to:", output_path)
