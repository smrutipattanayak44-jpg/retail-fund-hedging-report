
import pandas as pd
from pathlib import Path
from sqlalchemy import text

from app.db.database import engine


BASE_DIR = Path(__file__).resolve().parents[2]

OUTPUT_FILE = (
    BASE_DIR / "reports" / "october_transaction_analysis.xlsx"
)

INVESTOR_CLASSES = {
    "0101": "A",
    "0102": "C",
    "0103": "B",
    "0104": "D"
}


def analyse_october_transactions():

    query = text("""
        SELECT
            inv.investor_code,
            tt.type_code,
            tt.type_name,
            jl.account_code,
            ga.account_name,
            jl.sub_account_code,
            gsa.sub_account_name,
            jl.dr_cr,
            COUNT(*) AS line_count,
            SUM(jl.amount) AS total_amount
        FROM journal_line jl
        JOIN investor inv
            ON jl.investor_id = inv.investor_id
        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        JOIN transaction_type tt
            ON jt.type_code = tt.type_code
        JOIN gl_account ga
            ON jl.account_code = ga.account_code
        LEFT JOIN gl_sub_account gsa
            ON jl.account_code = gsa.account_code
            AND jl.sub_account_code = gsa.sub_account_code
        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
          AND jb.status = 'POSTED'
        GROUP BY
            inv.investor_code,
            tt.type_code,
            tt.type_name,
            jl.account_code,
            ga.account_name,
            jl.sub_account_code,
            gsa.sub_account_name,
            jl.dr_cr
        ORDER BY
            inv.investor_code,
            tt.type_code,
            jl.account_code,
            jl.sub_account_code
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    # Map investor code to share class
    df["investor_code"] = (
        df["investor_code"].astype(str).str.zfill(4)
    )

    df["share_class"] = df["investor_code"].map(
        INVESTOR_CLASSES
    )

    df["total_amount"] = df["total_amount"].round(2)

    # Summary by share class and transaction type
    transaction_summary = (
        df.groupby(
            ["share_class", "type_code", "type_name"]
        )
        .agg(
            line_count=("line_count", "sum"),
            total_amount=("total_amount", "sum")
        )
        .reset_index()
    )

    # Summary by share class, transaction type and GL account
    account_summary = (
        df.groupby(
            [
                "share_class",
                "type_code",
                "type_name",
                "account_code",
                "account_name"
            ]
        )["total_amount"]
        .sum()
        .reset_index()
    )

    # Check transaction-type balance
    balance_check = (
        df.groupby(["type_code", "type_name"])
        ["total_amount"]
        .sum()
        .reset_index()
    )

    print("\n========== OCTOBER TRANSACTION SUMMARY ==========\n")
    print(transaction_summary.to_string(index=False))

    print("\n========== GL ACCOUNT SUMMARY ==========\n")
    print(account_summary.to_string(index=False))

    print("\n========== TRANSACTION BALANCE CHECK ==========\n")
    print(balance_check.to_string(index=False))

    # Export results
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:

        transaction_summary.to_excel(
            writer,
            sheet_name="Transaction Summary",
            index=False
        )

        account_summary.to_excel(
            writer,
            sheet_name="GL Account Summary",
            index=False
        )

        balance_check.to_excel(
            writer,
            sheet_name="Balance Check",
            index=False
        )

        df.to_excel(
            writer,
            sheet_name="Detailed Data",
            index=False
        )

    print("\nAnalysis Excel created successfully:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    analyse_october_transactions()
