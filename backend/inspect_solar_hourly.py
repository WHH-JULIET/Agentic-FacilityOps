
import pandas as pd

df = pd.read_csv(
    "data/processed/consolidated_energy.csv",
    parse_dates=["Timestamp"]
)

df["Hour"] = df["Timestamp"].dt.hour

print("\n========== SOLAR GENERATION BY HOUR ==========")

hourly = df.groupby("Hour")["Solar (MW)"].agg(
    ["count", "mean", "min", "max"]
)

hourly["Negative"] = df.groupby("Hour")["Solar (MW)"].apply(
    lambda x: (x < 0).sum()
)

hourly["Zero"] = df.groupby("Hour")["Solar (MW)"].apply(
    lambda x: (x == 0).sum()
)

hourly["Positive"] = df.groupby("Hour")["Solar (MW)"].apply(
    lambda x: (x > 0).sum()
)

print(hourly.round(2).to_string())

print("\n========== SOLAR GENERATION BY DATE ==========")

df["Date"] = df["Timestamp"].dt.date

daily = df.groupby("Date")["Solar (MW)"].agg(
    ["mean", "min", "max"]
)

print(daily.head(10).round(2).to_string())

print("\nInspection completed.")
