
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
INPUT_DIR = BASE_DIR / "data" / "input"

files = [
    "hedging_report_2026-11.xlsx",
    "transfer_agent_2026-11.xlsx",
    "transfer_agent_2026-12.xlsx",
]

for filename in files:

    file_path = INPUT_DIR / filename

    print("\n" + "=" * 80)
    print("FILE:", filename)
    print("=" * 80)

    excel = pd.ExcelFile(file_path)

    for sheet_name in excel.sheet_names:

        df = pd.read_excel(
            file_path,
            sheet_name=sheet_name,
            header=None
        )

        print("\nSHEET:", sheet_name)
        print("Rows:", len(df))
        print("Columns:", len(df.columns))

        print("\nFirst 8 rows:")
        print(df.head(8).to_string(index=False, header=False))
