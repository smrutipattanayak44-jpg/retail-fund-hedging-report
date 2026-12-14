
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR / "data" / "input" / "transfer_agent_2026-12.xlsx"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" / "transfer_agent_summary_december.xlsx"
)

CLASSES = ["A", "B", "C", "D"]

REQUIRED_COLUMNS = [
    "Date",
    "Share class",
    "Transaction type",
    "Amount (GBP)"
]


def generate_transfer_agent_summary():

    # Step 1: Check input file
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Transfer agent file not found: {INPUT_FILE}"
        )

    # Step 2: Read Excel file
    df = pd.read_excel(INPUT_FILE, header=2)

    df.columns = df.columns.astype(str).str.strip()

    # Step 3: Validate required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Step 4: Remove completely empty rows
    df = df.dropna(
        subset=["Date", "Share class", "Transaction type"]
    ).copy()

    # Step 5: Clean transaction types and share classes
    df["Transaction type"] = (
        df["Transaction type"].astype(str).str.strip().str.upper()
    )

    df["Share class"] = (
        df["Share class"].astype(str).str.strip().str.upper()
    )

    # Step 6: Convert dates and amounts
    df["Date"] = pd.to_datetime(
        df["Date"],
        errors="coerce"
    )

    df["Amount (GBP)"] = pd.to_numeric(
        df["Amount (GBP)"],
        errors="coerce"
    )

    if df["Date"].isna().any():
        raise ValueError("Invalid transaction date found.")

    if df["Amount (GBP)"].isna().any():
        raise ValueError("Invalid transaction amount found.")

    # Step 7: Extract share class
    extracted_classes = df["Share class"].str.extract(
        r"^MRF-([A-D])-GBP$",
        expand=False
    )

    if extracted_classes.isna().any():
        invalid_values = df.loc[
            extracted_classes.isna(), "Share class"
        ].unique().tolist()

        raise ValueError(
            f"Invalid share-class values found: {invalid_values}"
        )

    df["Share class"] = extracted_classes

    # Step 8: Identify transaction month
    df["Month"] = df["Date"].dt.strftime("%Y-%m")

    # Step 9: Filter November redemptions
    november_redemptions = (
        df[
            (df["Month"] == "2026-11")
            & (df["Transaction type"] == "RED")
        ]
        .groupby("Share class")["Amount (GBP)"]
        .sum()
        .abs()
    )

    # Step 10: Filter December subscriptions
    december_subscriptions = (
        df[
            (df["Month"] == "2026-12")
            & (df["Transaction type"] == "SUB")
        ]
        .groupby("Share class")["Amount (GBP)"]
        .sum()
    )

    # Step 11: Keep internal transfers separate
    transfers = (
        df[df["Transaction type"] == "TRF"]
        .groupby(
            ["Month", "Share class"]
        )["Amount (GBP)"]
        .sum()
        .unstack(fill_value=0)
        .reindex(columns=CLASSES, fill_value=0)
    )

    # Step 12: Validate monthly transfer balances
    if not transfers.empty:

        monthly_transfer_totals = transfers.sum(axis=1)

        unbalanced = monthly_transfer_totals[
            monthly_transfer_totals.round(2) != 0
        ]

        if not unbalanced.empty:
            raise ValueError(
                "Internal transfers do not balance:\n"
                f"{unbalanced}"
            )

    # Step 13: Create share-class summary
    summary = pd.DataFrame(index=CLASSES)

    summary.index.name = "Share class"

    summary["November redemptions"] = (
        november_redemptions.reindex(
            CLASSES,
            fill_value=0
        )
    )

    summary["December subscriptions"] = (
        december_subscriptions.reindex(
            CLASSES,
            fill_value=0
        )
    )

    summary = summary.round(2)

    # Step 14: Print results
    print("\n========== TRANSFER AGENT SUMMARY ==========\n")
    print(summary.to_string())

    print(
        "\nNovember redemption total:",
        round(summary["November redemptions"].sum(), 2)
    )

    print(
        "\nDecember subscription total:",
        round(summary["December subscriptions"].sum(), 2)
    )

    print("\n========== CLASS TRANSFERS ==========\n")
    print(transfers.to_string())

    print("\nMonthly transfer balance:")
    print(transfers.sum(axis=1).to_string())

    # Step 15: Export Excel workbook
    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl"
    ) as writer:

        summary.to_excel(
            writer,
            sheet_name="Summary"
        )

        transfers.to_excel(
            writer,
            sheet_name="Transfers"
        )

        df.to_excel(
            writer,
            sheet_name="Transactions",
            index=False
        )

    print("\nTransfer-agent validation passed.")
    print("\nExcel report created:")
    print(OUTPUT_FILE)


if __name__ == "__main__":

    try:
        generate_transfer_agent_summary()

    except Exception as error:
        print("\nTRANSFER AGENT PROCESSING FAILED")
        print("Reason:", error)
        raise
