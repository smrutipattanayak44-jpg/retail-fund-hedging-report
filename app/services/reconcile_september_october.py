
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.db.database import engine


BASE_DIR = Path(__file__).resolve().parents[2]

REFERENCE_FILE = (
    BASE_DIR / "data" / "input" / "hedging_report_2026-11.xlsx"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" / "september_october_reconciliation.xlsx"
)

CLASSES = ["A", "B", "C", "D"]

INVESTOR_CLASSES = {
    "0101": "A",
    "0102": "C",
    "0103": "B",
    "0104": "D"
}

CATEGORIES = [
    "Equities",
    "Government bonds",
    "Corporate bonds",
    "Money market funds",
    "Cash",
    "Receivables",
    "Payables",
    "Accrued expenses"
]

INVESTMENT_MAPPING = {
    ("1200", "10"): "Equities",
    ("1200", "20"): "Government bonds",
    ("1200", "30"): "Corporate bonds",
    ("1200", "40"): "Money market funds"
}

ACCOUNT_MAPPING = {
    "1010": "Cash",
    "1100": "Receivables",
    "2010": "Payables",
    "2100": "Accrued expenses"
}


def get_category(row):

    account = str(row["account_code"]).strip()
    sub_account = str(row["sub_account_code"]).strip()

    if account == "1200":
        return INVESTMENT_MAPPING.get((account, sub_account))

    return ACCOUNT_MAPPING.get(account)


def reconcile_balances():

    # 1. Read September general ledger from reference workbook
    september = pd.read_excel(
        REFERENCE_FILE,
        sheet_name="GL to Sep 2026",
        header=2,
        dtype=str
    )

    september["Investor"] = (
        september["Investor"].str.strip().str.zfill(4)
    )

    september["Share class"] = (
        september["Investor"].map(INVESTOR_CLASSES)
    )

    september["Amount (GBP)"] = pd.to_numeric(
        september["Amount (GBP)"],
        errors="coerce"
    ).fillna(0)

    september["account_code"] = september["Account"].astype(str).str.strip()
    september["sub_account_code"] = (
        september["Sub-account"].astype(str).str.strip()
    )

    september["Category"] = september.apply(
        get_category, axis=1
    )

    september_summary = (
        september.dropna(subset=["Category", "Share class"])
        .groupby(["Share class", "Category"])["Amount (GBP)"]
        .sum()
        .unstack(fill_value=0)
    )

    # 2. Read cumulative posted database balances through October
    query = text("""
        SELECT
            inv.investor_code,
            jl.account_code,
            jl.sub_account_code,
            SUM(jl.amount) AS balance
        FROM journal_line jl
        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        JOIN investor inv
            ON jl.investor_id = inv.investor_id
        WHERE jb.fund_id = 1
          AND jb.period_code <= '202610'
          AND jb.status = 'POSTED'
        GROUP BY
            inv.investor_code,
            jl.account_code,
            jl.sub_account_code
    """)

    with engine.connect() as connection:
        october = pd.read_sql(query, connection)

    october["investor_code"] = (
        october["investor_code"].astype(str).str.zfill(4)
    )

    october["Share class"] = (
        october["investor_code"].map(INVESTOR_CLASSES)
    )

    october["account_code"] = (
        october["account_code"].astype(str).str.strip()
    )

    october["sub_account_code"] = (
        october["sub_account_code"].astype(str).str.strip()
    )

    october["Category"] = october.apply(
        get_category, axis=1
    )

    october_summary = (
        october.dropna(subset=["Category", "Share class"])
        .groupby(["Share class", "Category"])["balance"]
        .sum()
        .unstack(fill_value=0)
    )

    # 3. Align categories and classes
    september_summary = september_summary.reindex(
        index=CLASSES,
        columns=CATEGORIES,
        fill_value=0
    )

    october_summary = october_summary.reindex(
        index=CLASSES,
        columns=CATEGORIES,
        fill_value=0
    )

    # 4. Calculate movement
    movement = october_summary - september_summary

    # 5. Calculate net assets
    september_summary["Net assets"] = (
        september_summary[CATEGORIES].sum(axis=1)
    )

    october_summary["Net assets"] = (
        october_summary[CATEGORIES].sum(axis=1)
    )

    movement["Net assets"] = (
        movement[CATEGORIES].sum(axis=1)
    )

    # 6. Display results
    print("\n========== SEPTEMBER CLOSING BALANCES ==========\n")
    print(september_summary.round(2).to_string())

    print("\n========== OCTOBER CLOSING BALANCES ==========\n")
    print(october_summary.round(2).to_string())

    print("\n========== SEPTEMBER TO OCTOBER MOVEMENT ==========\n")
    print(movement.round(2).to_string())

    # 7. Export reconciliation workbook
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:

        september_summary.round(2).to_excel(
            writer, sheet_name="September"
        )

        october_summary.round(2).to_excel(
            writer, sheet_name="October"
        )

        movement.round(2).to_excel(
            writer, sheet_name="Movement"
        )

    print("\nReconciliation Excel created:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    reconcile_balances()
