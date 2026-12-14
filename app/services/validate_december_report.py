
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

NAV_FILE = BASE_DIR / "reports" / "october_2026_nav.xlsx"

SOURCE_FILE = (
    BASE_DIR / "data" / "input" / "transfer_agent_2026-12.xlsx"
)

REPORT_FILE = (
    BASE_DIR / "reports"
    / "Mithya_Retail_Fund_Hedging_Report_December_2026.xlsx"
)

CLASSES = ["A", "B", "C", "D"]


def validate_december_report():

    print("\n========== DECEMBER REPORT VALIDATION ==========\n")

    # Check input files
    for file_path in [NAV_FILE, SOURCE_FILE, REPORT_FILE]:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required file not found: {file_path}"
            )

    # Read October NAV
    nav = pd.read_excel(NAV_FILE, index_col=0)

    # Read original transfer-agent workbook
    source = pd.read_excel(SOURCE_FILE, header=2)

    # Read generated report
    report = pd.read_excel(REPORT_FILE, header=2)

    source.columns = source.columns.astype(str).str.strip()

    # Clean original transaction data
    source = source.dropna(
        subset=["Date", "Share class", "Transaction type"]
    ).copy()

    source["Date"] = pd.to_datetime(
        source["Date"], errors="coerce"
    )

    source["Amount (GBP)"] = pd.to_numeric(
        source["Amount (GBP)"], errors="coerce"
    )

    source["Transaction type"] = (
        source["Transaction type"].astype(str).str.strip().str.upper()
    )

    source["Share class"] = (
        source["Share class"].astype(str).str.strip().str.upper()
        .str.extract(r"^MRF-([A-D])-GBP$", expand=False)
    )

    if source[["Date", "Amount (GBP)", "Share class"]].isna().any().any():
        raise ValueError("Invalid date, amount or share class in source.")

    source["Month"] = source["Date"].dt.strftime("%Y-%m")

    # Independently calculate November redemptions
    raw_redemptions = (
        source[
            (source["Month"] == "2026-11")
            & (source["Transaction type"] == "RED")
        ]
        .groupby("Share class")["Amount (GBP)"]
        .sum()
        .abs()
        .reindex(CLASSES, fill_value=0)
    )

    # Independently calculate December subscriptions
    raw_subscriptions = (
        source[
            (source["Month"] == "2026-12")
            & (source["Transaction type"] == "SUB")
        ]
        .groupby("Share class")["Amount (GBP)"]
        .sum()
        .reindex(CLASSES, fill_value=0)
    )

    # Independently check internal transfers
    transfers = source[
        source["Transaction type"] == "TRF"
    ].copy()

    transfers["Month"] = transfers["Date"].dt.strftime("%Y-%m")

    transfer_totals = transfers.groupby("Month")[
        "Amount (GBP)"
    ].sum()

    for month, amount in transfer_totals.items():
        if round(amount, 2) != 0:
            raise ValueError(
                f"Transfers do not balance for {month}: {amount}"
            )

    # Validate expected report rows
    expected_classes = [
        f"Class {c} (GBP)" for c in CLASSES
    ]

    actual_classes = report["Share class"].iloc[:4].tolist()

    if actual_classes != expected_classes:
        raise ValueError("Share-class rows do not match expected classes.")

    if report["Share class"].iloc[4] != "Totals":
        raise ValueError("Totals row is missing.")

    # Compare each report value with original source
    for position, share_class in enumerate(CLASSES):

        report_row = report.iloc[position]

        checks = {
            "October NAV": (
                float(nav.loc[share_class, "Net assets"]),
                float(report_row["NAV (Oct 2026)"])
            ),
            "November redemptions": (
                float(raw_redemptions.loc[share_class]),
                float(report_row["Redemptions (Nov 2026)"])
            ),
            "December subscriptions": (
                float(raw_subscriptions.loc[share_class]),
                float(report_row["Subscriptions (Dec 2026)"])
            )
        }

        for label, (expected, actual) in checks.items():

            if round(expected, 2) != round(actual, 2):
                raise ValueError(
                    f"{label} mismatch for Class {share_class}. "
                    f"Source: {expected}, Report: {actual}"
                )

            print(
                f"PASS: Class {share_class} - {label}"
            )

    # Validate totals
    columns = [
        "NAV (Oct 2026)",
        "Redemptions (Nov 2026)",
        "Subscriptions (Dec 2026)"
    ]

    for column in columns:

        calculated = round(
            report.iloc[:4][column].sum(), 2
        )

        displayed = round(
            float(report.iloc[4][column]), 2
        )

        if calculated != displayed:
            raise ValueError(
                f"Total mismatch in {column}"
            )

        print(f"PASS: {column} total = {displayed:,.2f}")

    print("\nPASS: Internal transfers balance to zero.")
    print("\nALL DECEMBER REPORT VALIDATIONS PASSED.")


if __name__ == "__main__":

    try:
        validate_december_report()

    except Exception as error:
        print("\nVALIDATION FAILED:", error)
        raise
