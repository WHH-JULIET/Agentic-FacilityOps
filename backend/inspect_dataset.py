
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/raw/india_grid_energy")

files = sorted(DATA_DIR.glob("*.xlsx"))

print(f"\nTotal Excel files: {len(files)}")
print("=" * 90)

for file in files:
    try:
        # Read the first worksheet containing actual measurements
        df = pd.read_excel(file, sheet_name="Sheet1")

        # First row contains column identifiers.
        # Second row contains readable measurement labels.
        # Third row onwards contains actual observations.
        df = df.iloc[2:].copy()

        df["Time"] = pd.to_datetime(df["Time"], errors="coerce")
        df = df.dropna(subset=["Time"])

        if df.empty:
            print(f"\n{file.name}: No valid timestamps")
            continue

        differences = (
            df["Time"].sort_values().diff().dropna()
        )

        print(f"\nFILE: {file.name}")
        print("Rows:", len(df))
        print("Start:", df["Time"].min())
        print("End:", df["Time"].max())

        if not differences.empty:
            print("Median interval:", differences.median())
            print("Most common intervals:")
            print(differences.value_counts().head(3))

        print("Duplicate timestamps:", df["Time"].duplicated().sum())

    except Exception as e:
        print(f"\nError reading {file.name}: {e}")
