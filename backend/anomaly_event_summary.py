
import pandas as pd
from pathlib import Path

INPUT_FILE = Path(
    "data/processed/anomalies/all_anomaly_results.csv"
)

OUTPUT_DIR = Path("data/processed/anomalies")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(INPUT_FILE, parse_dates=["Timestamp"])
df = df.sort_values("Timestamp").reset_index(drop=True)

# Identify separate continuous anomaly events
df["New_Event"] = (
    df["Is_Anomaly"] != df["Is_Anomaly"].shift()
)

df["Event_ID"] = df["New_Event"].cumsum()

anomalies = df[df["Is_Anomaly"]].copy()

# Group consecutive anomalies into events
events = anomalies.groupby("Event_ID").agg(
    Start_Time=("Timestamp", "min"),
    End_Time=("Timestamp", "max"),
    Number_Of_Readings=("Timestamp", "count"),
    Average_Demand_MW=("Demand (MW)", "mean"),
    Average_Wind_MW=("Wind (MW)", "mean"),
    Average_Generation_MW=("Total Generation (MW)", "mean"),
    Highest_Anomaly_Score=("Anomaly_Score", "max")
).reset_index(drop=True)

events["Duration_Hours"] = (
    (events["End_Time"] - events["Start_Time"])
    / pd.Timedelta(hours=1)
) + 1

# Save event summary
output_file = OUTPUT_DIR / "anomaly_events.csv"
events.to_csv(output_file, index=False)

print("\n========== ANOMALY EVENT SUMMARY ==========")

print("Total anomalous readings:", len(anomalies))
print("Total separate anomaly events:", len(events))

print("\n========== LONGEST ANOMALY EVENTS ==========")

print(
    events.sort_values(
        "Duration_Hours", ascending=False
    ).head(15).to_string(index=False)
)

print("\n========== HIGHEST SCORING EVENTS ==========")

print(
    events.sort_values(
        "Highest_Anomaly_Score", ascending=False
    ).head(10).to_string(index=False)
)

print("\n========== RESULTS SAVED ==========")
print(output_file)
