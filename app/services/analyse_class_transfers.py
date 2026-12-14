
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR / "data" / "input" / "transfer_agent_2026-12.xlsx"
)


def analyse_transfers():

    df = pd.read_excel(INPUT_FILE, header=2)

    df.columns = df.columns.str.strip()

    transfers = df[
        df["Transaction type"].astype(str).str.strip() == "TRF"
    ].copy()

    # Derive month from transaction date
    transfers["Date"] = pd.to_datetime(transfers["Date"])
    transfers["Month"] = transfers["Date"].dt.strftime("%Y-%m")

    print("\n========== SHARE CLASS TRANSFERS ==========\n")
    print(transfers.to_string(index=False))

    print("\n========== TRANSFER SUMMARY ==========\n")

    summary = transfers.groupby("Month")["Amount (GBP)"].agg(
        ["count", "sum"]
    )

    print(summary.to_string())

    print("\n========== TRANSFERS BY SHARE CLASS ==========\n")

    class_summary = transfers.groupby(
        ["Month", "Share class"]
    )["Amount (GBP)"].sum()

    print(class_summary.to_string())


if __name__ == "__main__":
    analyse_transfers()
