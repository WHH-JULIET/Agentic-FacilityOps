
import pandas as pd
from pathlib import Path

INPUT_FILE = Path(
    "data/processed/anomalies/all_anomaly_results.csv"
)

OUTPUT_DIR = Path("data/processed/anomalies")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(INPUT_FILE, parse_dates=["Timestamp"])
df = df.sort_values("Timestamp").reset_index(drop=True)

# Calculate changes from the previous hour
df["Demand_Change_Percent"] = (
    df["Demand (MW)"].pct_change() * 100
)

df["Generation_Change_Percent"] = (
    df["Total Generation (MW)"].pct_change() * 100
)

# Identify sudden changes for investigation
df["Sudden_Demand_Change"] = (
    df["Demand_Change_Percent"].abs() > 20
)

df["Sudden_Generation_Change"] = (
    df["Generation_Change_Percent"].abs() > 20
)

# Count consecutive anomalous hours
df["Anomaly_Group"] = (
    df["Is_Anomaly"] != df["Is_Anomaly"].shift()
).cumsum()

df["Consecutive_Anomaly_Hours"] = 0

anomaly_groups = df[df["Is_Anomaly"]].groupby(
    "Anomaly_Group"
)

for _, group in anomaly_groups:
    df.loc[group.index, "Consecutive_Anomaly_Hours"] = len(group)

# Keep only flagged readings
anomalies = df[df["Is_Anomaly"]].copy()

# Assign investigation categories
def classify(row):

    reasons = []

    if row["Sudden_Demand_Change"]:
        reasons.append("Sudden demand change")

    if row["Sudden_Generation_Change"]:
        reasons.append("Sudden generation change")

    if row["Consecutive_Anomaly_Hours"] >= 3:
        reasons.append("Sustained anomaly pattern")

    if not reasons:
        reasons.append("Unusual combined feature pattern")

    return "; ".join(reasons)


anomalies["Investigation_Category"] = anomalies.apply(
    classify, axis=1
)

# Select useful columns
report = anomalies[
    [
        "Timestamp",
        "Demand (MW)",
        "Wind (MW)",
        "Total Generation (MW)",
        "Anomaly_Score",
        "Demand_Change_Percent",
        "Generation_Change_Percent",
        "Consecutive_Anomaly_Hours",
        "Investigation_Category"
    ]
].copy()

# Save investigation report
output_file = OUTPUT_DIR / "anomaly_investigation.csv"
report.to_csv(output_file, index=False)

print("\n========== ANOMALY INVESTIGATION SUMMARY ==========")

print("Total anomalies:", len(report))

print(
    "\nInvestigation categories:"
)

print(
    report["Investigation_Category"]
    .value_counts()
    .to_string()
)

print("\n========== TOP 15 FOR INVESTIGATION ==========")

print(
    report.sort_values(
        "Anomaly_Score", ascending=False
    ).head(15).to_string(index=False)
)

print("\n========== REPORT SAVED ==========")
print(output_file)
