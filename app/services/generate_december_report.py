
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


BASE_DIR = Path(__file__).resolve().parents[2]

NAV_FILE = BASE_DIR / "reports" / "october_2026_nav.xlsx"

TRANSFER_FILE = (
    BASE_DIR / "reports" / "transfer_agent_summary_december.xlsx"
)

OUTPUT_FILE = (
    BASE_DIR / "reports"
    / "Mithya_Retail_Fund_Hedging_Report_December_2026.xlsx"
)

CLASSES = ["A", "B", "C", "D"]

NAV_COLUMN = "Net assets"

REDEMPTION_COLUMN = "November redemptions"

SUBSCRIPTION_COLUMN = "December subscriptions"


def check_input_files():

    for file_path in [NAV_FILE, TRANSFER_FILE]:

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required input file not found: {file_path}"
            )


def validate_source_data(nav, transfer):

    # Check required NAV data
    if NAV_COLUMN not in nav.columns:
        raise ValueError(
            f"Missing NAV column: {NAV_COLUMN}"
        )

    # Check required transfer agent columns
    required_columns = [
        REDEMPTION_COLUMN,
        SUBSCRIPTION_COLUMN
    ]

    for column in required_columns:
        if column not in transfer.columns:
            raise ValueError(
                f"Missing transfer agent column: {column}"
            )

    # Check all four share classes
    for share_class in CLASSES:

        if share_class not in nav.index:
            raise ValueError(
                f"Missing share class {share_class} in NAV data"
            )

        if share_class not in transfer.index:
            raise ValueError(
                f"Missing share class {share_class} in transfer data"
            )

    # Check numeric values
    values = []

    for share_class in CLASSES:

        values.extend([
            nav.loc[share_class, NAV_COLUMN],
            transfer.loc[share_class, REDEMPTION_COLUMN],
            transfer.loc[share_class, SUBSCRIPTION_COLUMN]
        ])

    numeric_values = pd.to_numeric(
        pd.Series(values),
        errors="coerce"
    )

    if numeric_values.isna().any():
        raise ValueError(
            "Source data contains missing or non-numeric values."
        )


def generate_report():

    print("\nChecking input files...")

    check_input_files()

    # Read October closing NAV
    nav = pd.read_excel(
        NAV_FILE,
        index_col=0
    )

    # Read transfer agent summary
    transfer = pd.read_excel(
        TRANSFER_FILE,
        sheet_name="Summary",
        index_col=0
    )

    print("Input files found.")

    # Validate source data
    validate_source_data(nav, transfer)

    print("Source data validation passed.")

    # Prepare report
    report = pd.DataFrame({

        "Share class": [
            f"Class {c} (GBP)" for c in CLASSES
        ],

        "NAV (Oct 2026)": [
            float(nav.loc[c, NAV_COLUMN]) for c in CLASSES
        ],

        "Redemptions (Nov 2026)": [
            float(transfer.loc[c, REDEMPTION_COLUMN])
            for c in CLASSES
        ],

        "Subscriptions (Dec 2026)": [
            float(transfer.loc[c, SUBSCRIPTION_COLUMN])
            for c in CLASSES
        ]
    })

    # Calculate totals
    total_row = {
        "Share class": "Totals",
        "NAV (Oct 2026)": round(
            report["NAV (Oct 2026)"].sum(), 2
        ),
        "Redemptions (Nov 2026)": round(
            report["Redemptions (Nov 2026)"].sum(), 2
        ),
        "Subscriptions (Dec 2026)": round(
            report["Subscriptions (Dec 2026)"].sum(), 2
        )
    }

    report = pd.concat(
        [report, pd.DataFrame([total_row])],
        ignore_index=True
    )

    # Validate report totals against source totals, if present
    source_total_checks = [
        (nav, NAV_COLUMN, "NAV"),
        (transfer, REDEMPTION_COLUMN, "Redemptions"),
        (transfer, SUBSCRIPTION_COLUMN, "Subscriptions")
    ]

    for source, column, label in source_total_checks:

        if "Total" in source.index:

            source_total = round(
                float(source.loc["Total", column]), 2
            )

            report_total = round(
                float(report.iloc[4][
                    {
                        "NAV": "NAV (Oct 2026)",
                        "Redemptions": "Redemptions (Nov 2026)",
                        "Subscriptions": "Subscriptions (Dec 2026)"
                    }[label]
                ]),
                2
            )

            if source_total != report_total:
                raise ValueError(
                    f"{label} total does not match source. "
                    f"Source: {source_total}, Report: {report_total}"
                )

    # Generate Excel workbook
    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl"
    ) as writer:

        report.to_excel(
            writer,
            sheet_name="Report",
            index=False,
            startrow=2
        )

        workbook = writer.book
        worksheet = writer.sheets["Report"]

        # Title
        worksheet.merge_cells("A1:D1")

        worksheet["A1"] = (
            "Mithya Retail Fund - Hedging Report - December 2026"
        )

        worksheet["A1"].font = Font(
            bold=True,
            size=16,
            color="FFFFFF"
        )

        worksheet["A1"].fill = PatternFill(
            "solid",
            fgColor="1F4E78"
        )

        worksheet["A1"].alignment = Alignment(
            horizontal="left",
            vertical="center"
        )

        worksheet.row_dimensions[1].height = 32

        # Header formatting
        for cell in worksheet[3]:

            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )

            cell.fill = PatternFill(
                "solid",
                fgColor="4472C4"
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True
            )

        # Currency number formatting
        for row in range(4, 9):

            for col in range(2, 5):

                worksheet.cell(
                    row=row,
                    column=col
                ).number_format = '#,##0.00'

        # Highlight total row
        for cell in worksheet[8]:

            cell.font = Font(bold=True)

            cell.fill = PatternFill(
                "solid",
                fgColor="D9EAF7"
            )

        # Column widths
        widths = [28, 23, 27, 29]

        for index, width in enumerate(widths, start=1):

            worksheet.column_dimensions[
                get_column_letter(index)
            ].width = width

        # Borders
        thin_border = Border(
            bottom=Side(
                style="thin",
                color="D9E1F2"
            )
        )

        for row in worksheet.iter_rows(
            min_row=3,
            max_row=8,
            min_col=1,
            max_col=4
        ):

            for cell in row:
                cell.border = thin_border

        # Freeze header
        worksheet.freeze_panes = "B4"

        # Print settings
        worksheet.sheet_view.showGridLines = False
        worksheet.sheet_properties.pageSetUpPr.fitToPage = True
        worksheet.page_setup.fitToWidth = 1
        worksheet.page_setup.fitToHeight = 1
        worksheet.page_setup.orientation = "landscape"

    print("\n========== DECEMBER HEDGING REPORT ==========\n")

    print(report.to_string(index=False))

    print("\nSource validation: PASSED")

    print("\nReport generated successfully:")
    print(OUTPUT_FILE)


if __name__ == "__main__":

    try:
        generate_report()

    except Exception as error:

        print("\nREPORT GENERATION FAILED")
        print("Reason:", error)

        raise
