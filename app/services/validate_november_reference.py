
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    BASE_DIR
    / "data"
    / "input"
    / "hedging_report_2026-11.xlsx"
)


def validate_november_reference():

    # Step 1: Read general ledger data
    gl = pd.read_excel(
        INPUT_FILE,
        sheet_name="GL to Sep 2026",
        header=2,
        dtype={
            "Investor": str,
            "Account": str,
            "Sub-account": str
        }
    )

    # Step 2: Read transfer agent and reference report
    ta = pd.read_excel(
        INPUT_FILE,
        sheet_name="Transfer agent",
        header=2
    )

    expected = pd.read_excel(
        INPUT_FILE,
        sheet_name="Report",
        header=2
    )

    # Step 3: Map investor codes to correct share classes
    investor_classes = {
        "0101": "A",
        "0102": "C",
        "0103": "B",
        "0104": "D"
    }

    gl["Share class"] = gl["Investor"].astype(str).str.zfill(4).map(
        investor_classes
    )

    gl["Amount (GBP)"] = pd.to_numeric(
        gl["Amount (GBP)"],
        errors="coerce"
    )

    # Step 4: Map GL accounts to report categories
    investment_mapping = {
        ("1200", "10"): "Equities",
        ("1200", "20"): "Government bonds",
        ("1200", "30"): "Corporate bonds",
        ("1200", "40"): "Money market funds"
    }

    other_account_mapping = {
        "1010": "Cash",
        "1100": "Receivables",
        "2010": "Payables",
        "2100": "Accrued expenses"
    }

    def get_category(row):

        account = str(row["Account"]).strip()
        sub_account = str(row["Sub-account"]).strip()

        if account == "1200":
            return investment_mapping.get(
                (account, sub_account)
            )

        return other_account_mapping.get(account)

    gl["Category"] = gl.apply(
        get_category,
        axis=1
    )

    # Step 5: Calculate September NAV by share class
    rollup = (
        gl.dropna(subset=["Category", "Share class"])
        .groupby(["Share class", "Category"])["Amount (GBP)"]
        .sum()
        .unstack(fill_value=0)
    )

    categories = [
        "Equities",
        "Government bonds",
        "Corporate bonds",
        "Money market funds",
        "Cash",
        "Receivables",
        "Payables",
        "Accrued expenses"
    ]

    rollup = rollup.reindex(
        index=["A", "B", "C", "D"],
        columns=categories,
        fill_value=0
    )

    rollup["NAV"] = rollup[categories].sum(axis=1)

    # Step 6: Prepare transfer agent data
    ta.columns = ta.columns.str.strip()

    ta["Amount (GBP)"] = pd.to_numeric(
        ta["Amount (GBP)"],
        errors="coerce"
    )

    ta["Share class code"] = (
        ta["Share class"]
        .astype(str)
        .str.extract(r"MRF-([A-D])-GBP")[0]
    )

    # Step 7: Calculate October redemptions
    redemptions = (
        -ta[
            (ta["Month"] == "2026-10")
            & (ta["Transaction type"] == "RED")
        ]
        .groupby("Share class code")["Amount (GBP)"]
        .sum()
    )

    # Step 8: Calculate November subscriptions
    subscriptions = (
        ta[
            (ta["Month"] == "2026-11")
            & (ta["Transaction type"] == "SUB")
        ]
        .groupby("Share class code")["Amount (GBP)"]
        .sum()
    )

    # Step 9: Compare with original November report
    print(
        "\n========== NOVEMBER REFERENCE VALIDATION ==========\n"
    )

    all_passed = True

    for index, share_class in enumerate(["A", "B", "C", "D"]):

        expected_row = expected.iloc[index]

        actual_values = {
            "NAV": round(float(rollup.loc[share_class, "NAV"]), 2),
            "Redemptions": round(
                float(redemptions.get(share_class, 0)), 2
            ),
            "Subscriptions": round(
                float(subscriptions.get(share_class, 0)), 2
            )
        }

        expected_values = {
            "NAV": round(
                float(expected_row["NAV (Sep 2026)"]), 2
            ),
            "Redemptions": round(
                float(expected_row["Redemptions (Oct 2026)"]), 2
            ),
            "Subscriptions": round(
                float(expected_row["Subscriptions (Nov 2026)"]), 2
            )
        }

        passed = actual_values == expected_values

        if not passed:
            all_passed = False

        print(f"\nClass {share_class}")
        print("Python:", actual_values)
        print("Expected:", expected_values)
        print("Result:", "PASS" if passed else "CHECK")

    # Step 10: Final validation result
    print("\n==========================================")

    if all_passed:
        print(
            "SUCCESS: All four share classes match "
            "the reference report."
        )
    else:
        print(
            "VALIDATION FAILED: Please investigate "
            "the differences."
        )


if __name__ == "__main__":
    validate_november_reference()
