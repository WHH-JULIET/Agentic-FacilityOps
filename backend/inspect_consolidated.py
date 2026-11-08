from pathlib import Path
import pandas as pd

file = Path("data/raw/india_grid_energy/January 2024- June 2025.xlsx")

try:
    excel = pd.ExcelFile(file)

    print("Available sheets:")
    print(excel.sheet_names)

    for sheet in excel.sheet_names:
        print("\n" + "=" * 60)
        print("SHEET:", sheet)

        df = pd.read_excel(
            file,
            sheet_name=sheet,
            nrows=8
        )

        print("Columns:")
        print(df.columns.tolist())

        print("\nFirst 8 rows:")
        print(df.to_string(index=False))

except Exception as e:
    print("Error:", e)