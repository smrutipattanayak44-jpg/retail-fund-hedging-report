
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from app.db.database import engine


BASE_DIR = Path(__file__).resolve().parents[2]

REFERENCE_FILE = (
    BASE_DIR / "data" / "input" / "hedging_report_2026-11.xlsx"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" / "october_nav_reconciliation.xlsx"
)

CLASSES = ["A", "B", "C", "D"]

INVESTOR_CLASSES = {
    "0101": "A",
    "0102": "C",
    "0103": "B",
    "0104": "D"
}


def reconcile_october_nav():

    # Step 1: Read September NAV from reference report
    september = pd.read_excel(
        REFERENCE_FILE,
        sheet_name="Report",
        header=2
    )

    september_nav = {}

    for _, row in september.iterrows():

        share_class = str(row["Share class"]).replace(
            "Class ", ""
        ).replace(" (GBP)", "").strip()

        if share_class in CLASSES:
            september_nav[share_class] = float(
                row["NAV (Sep 2026)"]
            )

    # Step 2: Read October journal movements
    # Balance sheet accounts determine NAV:
    # Assets: 1010, 1100, 1200
    # Liabilities: 2010, 2100
    query = text("""
        SELECT
            inv.investor_code,
            tt.type_code,
            tt.type_name,

            SUM(
                CASE
                    WHEN jl.account_code IN
                        ('1010', '1100', '1200', '2010', '2100')
                    THEN jl.amount
                    ELSE 0
                END
            ) AS nav_impact

        FROM journal_line jl

        JOIN investor inv
            ON jl.investor_id = inv.investor_id

        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id

        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id

        JOIN transaction_type tt
            ON jt.type_code = tt.type_code

        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
          AND jb.status = 'POSTED'

        GROUP BY
            inv.investor_code,
            tt.type_code,
            tt.type_name

        ORDER BY
            inv.investor_code,
            tt.type_code
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    # Step 3: Identify share classes
    df["investor_code"] = (
        df["investor_code"].astype(str).str.zfill(4)
    )

    df["share_class"] = df["investor_code"].map(
        INVESTOR_CLASSES
    )

    df["nav_impact"] = pd.to_numeric(
        df["nav_impact"]
    )

    # Step 4: Create transaction impact table
    impact = (
        df.pivot_table(
            index="share_class",
            columns="type_code",
            values="nav_impact",
            aggfunc="sum",
            fill_value=0
        )
        .reindex(index=CLASSES, fill_value=0)
    )

    # Ensure every transaction column is present
    transaction_types = [
        "SUB", "RED", "BUY", "FEE", "INC", "VAL"
    ]

    impact = impact.reindex(
        columns=transaction_types,
        fill_value=0
    )

    # Step 5: Calculate October closing NAV
    impact["September NAV"] = pd.Series(september_nav)

    impact["October movement"] = impact[
        transaction_types
    ].sum(axis=1)

    impact["Calculated October NAV"] = (
        impact["September NAV"] + impact["October movement"]
    )

    # Step 6: Read actual October NAV from database
    october_query = text("""
        SELECT
            inv.investor_code,
            SUM(jl.amount) AS october_nav
        FROM journal_line jl
        JOIN investor inv
            ON jl.investor_id = inv.investor_id
        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        WHERE jb.fund_id = 1
          AND jb.period_code <= '202610'
          AND jb.status = 'POSTED'
          AND jl.account_code IN
              ('1010', '1100', '1200', '2010', '2100')
        GROUP BY inv.investor_code
    """)

    with engine.connect() as connection:
        actual_october = pd.read_sql(
            october_query, connection
        )

    actual_october["investor_code"] = (
        actual_october["investor_code"]
        .astype(str).str.zfill(4)
    )

    actual_october["share_class"] = (
        actual_october["investor_code"]
        .map(INVESTOR_CLASSES)
    )

    actual_october = actual_october.set_index(
        "share_class"
    )

    impact["Actual October NAV"] = (
        actual_october["october_nav"]
    )

    impact["Difference"] = (
        impact["Calculated October NAV"]
        - impact["Actual October NAV"]
    )

    impact = impact.round(2)

    # Step 7: Display reconciliation
    print("\n========== OCTOBER NAV MOVEMENT ==========\n")
    print(impact.to_string())

    # Step 8: Validate
    passed = impact["Difference"].abs().le(0.01).all()

    print("\n========== RECONCILIATION RESULT ==========\n")

    if passed:
        print("SUCCESS: All four share classes reconcile.")
    else:
        print("CHECK: Differences found. Investigate before proceeding.")

    # Step 9: Export Excel
    OUTPUT_FILE.parent.mkdir(
        parents=True, exist_ok=True
    )

    with pd.ExcelWriter(
        OUTPUT_FILE,
        engine="openpyxl"
    ) as writer:

        impact.to_excel(
            writer,
            sheet_name="October NAV Reconciliation"
        )

        df.to_excel(
            writer,
            sheet_name="Transaction Details",
            index=False
        )

    print("\nExcel file generated:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    reconcile_october_nav()
