
import pandas as pd
import numpy as np

from pathlib import Path
from sklearn.ensemble import IsolationForest

# =====================================
# 1. LOAD DATA
# =====================================

INPUT_FILE = Path("data/processed/consolidated_energy.csv")

OUTPUT_DIR = Path("data/processed/anomalies")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(INPUT_FILE, parse_dates=["Timestamp"])

df = df.sort_values("Timestamp").reset_index(drop=True)

# =====================================
# 2. FEATURE ENGINEERING
# =====================================

# Extract time features
hour = df["Timestamp"].dt.hour
day_of_year = df["Timestamp"].dt.day_of_year

# Cyclical encoding for time
df["Hour_Sin"] = np.sin(2 * np.pi * hour / 24)
df["Hour_Cos"] = np.cos(2 * np.pi * hour / 24)

df["Day_Sin"] = np.sin(2 * np.pi * day_of_year / 365.25)
df["Day_Cos"] = np.cos(2 * np.pi * day_of_year / 365.25)

# =====================================
# 3. SELECT MODEL FEATURES
# =====================================

# Solar is excluded temporarily because its
# negative readings need source verification.
features = [
    "Demand (MW)",
    "Wind (MW)",
    "Total Generation (MW)",
    "Hour_Sin",
    "Hour_Cos",
    "Day_Sin",
    "Day_Cos"
]

X = df[features]

# =====================================
# 4. TRAIN ISOLATION FOREST
# =====================================

model = IsolationForest(
    n_estimators=200,
    contamination=0.03,
    random_state=42
)

model.fit(X)

# =====================================
# 5. DETECT ANOMALIES
# =====================================

# -1 = Anomaly
#  1 = Normal

df["Anomaly_Label"] = model.predict(X)

# Higher score = more unusual
df["Anomaly_Score"] = -model.decision_function(X)

df["Is_Anomaly"] = df["Anomaly_Label"] == -1

# =====================================
# 6. SAVE RESULTS
# =====================================

anomalies = df[df["Is_Anomaly"]].copy()

anomalies.to_csv(
    OUTPUT_DIR / "detected_anomalies.csv",
    index=False
)

df.to_csv(
    OUTPUT_DIR / "all_anomaly_results.csv",
    index=False
)

# =====================================
# 7. DISPLAY SUMMARY
# =====================================

print("\n========== ANOMALY DETECTION RESULTS ==========")

print("Total records:", len(df))

print("Normal readings:", (~df["Is_Anomaly"]).sum())

print("Detected anomalies:", df["Is_Anomaly"].sum())

print(
    "Anomaly percentage:",
    round(df["Is_Anomaly"].mean() * 100, 2),
    "%"
)

print("\n========== TOP 10 ANOMALIES ==========")

print(
    anomalies.nlargest(10, "Anomaly_Score")[
        [
            "Timestamp",
            "Demand (MW)",
            "Wind (MW)",
            "Total Generation (MW)",
            "Anomaly_Score"
        ]
    ].to_string(index=False)
)

print("\n========== RESULTS SAVED ==========")

print("Detected anomalies:", OUTPUT_DIR / "detected_anomalies.csv")

print("All results:", OUTPUT_DIR / "all_anomaly_results.csv")
