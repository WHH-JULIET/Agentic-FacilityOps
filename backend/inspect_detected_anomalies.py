import pandas as pd
from pathlib import Path

FILE = Path("data/processed/anomalies/all_anomaly_results.csv")

df = pd.read_csv(FILE, parse_dates=["Timestamp"])

anomalies = df[df["Is_Anomaly"] == True].copy()
normal = df[df["Is_Anomaly"] == False].copy()

# 1. Anomalies by month
anomalies["Month"] = anomalies["Timestamp"].dt.to_period("M")

print("\n========== ANOMALIES BY MONTH ==========")
print(anomalies.groupby("Month").size())

# 2. Compare normal and anomalous readings
columns = [
    "Demand (MW)",
    "Wind (MW)",
    "Total Generation (MW)"
]

print("\n========== NORMAL VS ANOMALOUS READINGS ==========")
print("\nNormal readings:")
print(normal[columns].describe().round(2))

print("\nAnomalous readings:")
print(anomalies[columns].describe().round(2))

# 3. Find largest demand-generation differences
df["Demand_Generation_Difference_MW"] = (
    df["Demand (MW)"] - df["Total Generation (MW)"]
).abs()

print("\n========== LARGEST DEMAND-GENERATION DIFFERENCES ==========")
print(
    df.nlargest(10, "Demand_Generation_Difference_MW")[
        [
            "Timestamp",
            "Demand (MW)",
            "Total Generation (MW)",
            "Demand_Generation_Difference_MW",
            "Is_Anomaly"
        ]
    ].to_string(index=False)
)

# 4. Show top 20 anomalies
print("\n========== TOP 20 ANOMALIES ==========")
print(
    anomalies.nlargest(20, "Anomaly_Score")[
        [
            "Timestamp",
            "Demand (MW)",
            "Wind (MW)",
            "Total Generation (MW)",
            "Anomaly_Score"
        ]
    ].to_string(index=False)
)

# ==========================================
# MONTHLY ANOMALY RATE
# ==========================================

df["Timestamp"] = pd.to_datetime(df["Timestamp"])
df["Month"] = df["Timestamp"].dt.to_period("M")

monthly_report = df.groupby("Month").agg(
    Total_Readings=("Is_Anomaly", "count"),
    Anomalies=("Is_Anomaly", "sum")
).reset_index()

monthly_report["Anomaly_Percentage"] = (
    monthly_report["Anomalies"]
    / monthly_report["Total_Readings"]
) * 100

print("\n========== MONTHLY ANOMALY RATE ==========")
print(monthly_report.to_string(index=False))


# ==========================================
# CONTEXT AROUND TOP 5 ANOMALIES
# ==========================================

print("\n========== CONTEXT AROUND TOP 5 ANOMALIES ==========")

top_5 = (
    df[df["Is_Anomaly"]]
    .nlargest(5, "Anomaly_Score")
)

for _, anomaly in top_5.iterrows():

    timestamp = anomaly["Timestamp"]

    print(f"\nAnomaly timestamp: {timestamp}")

    context = df[
        (df["Timestamp"] >= timestamp - pd.Timedelta(hours=3))
        & (df["Timestamp"] <= timestamp + pd.Timedelta(hours=3))
    ]

    print(
        context[
            [
                "Timestamp",
                "Demand (MW)",
                "Wind (MW)",
                "Total Generation (MW)",
                "Is_Anomaly",
                "Anomaly_Score"
            ]
        ].to_string(index=False)
    )