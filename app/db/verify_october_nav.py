
import pandas as pd
from sqlalchemy import text

from app.db.database import engine


def verify_october_nav():

    query = text("""
        SELECT
            inv.investor_name,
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
            inv.investor_name,
            jl.account_code,
            jl.sub_account_code
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    # Convert account codes into consistent strings
    df["account_code"] = df["account_code"].astype(str)
    df["sub_account_code"] = df["sub_account_code"].astype(str)

    # Identify share class
    df["share_class"] = df["investor_name"].str.extract(
        r"Class ([A-D])"
    )

    # Map investment subaccounts
    investment_mapping = {
        ("1200", "10"): "Equities",
        ("1200", "20"): "Government bonds",
        ("1200", "30"): "Corporate bonds",
        ("1200", "40"): "Money market funds"
    }

    # Map other GL accounts
    account_mapping = {
        "1010": "Cash",
        "1100": "Receivables",
        "2010": "Payables",
        "2100": "Accrued expenses"
    }

    def get_category(row):

        account = row["account_code"]
        sub_account = row["sub_account_code"]

        if account == "1200":
            return investment_mapping.get(
                (account, sub_account)
            )

        return account_mapping.get(account)

    df["category"] = df.apply(get_category, axis=1)

    # Aggregate balances by share class and category
    report = (
        df.dropna(subset=["category"])
        .groupby(["share_class", "category"])["balance"]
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

    report = report.reindex(
        index=["A", "B", "C", "D"],
        columns=categories,
        fill_value=0
    )

    # Calculate net assets
    report["Net assets"] = report.sum(axis=1)

    report = report.round(2)

    print("\n========== OCTOBER 2026 NAV ==========\n")
    print(report.to_string())

    report.loc["Total"] = report.sum(axis=0)

    output_path = "reports/october_2026_nav.xlsx"
    report.to_excel(output_path)

    print("\nReport saved successfully:", output_path)


if __name__ == "__main__":
    verify_october_nav()
