
from sqlalchemy import text

from app.db.database import engine


def get_transaction_balances():

    query = text("""
        SELECT
            jb.batch_code,
            jt.transaction_id,
            jt.type_code,
            COUNT(jl.line_id) AS line_count,
            SUM(jl.amount) AS net_amount
        FROM journal_line jl
        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
        GROUP BY
            jb.batch_code,
            jt.transaction_id,
            jt.type_code
        ORDER BY jt.transaction_id
    """)

    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()

        print("\n========== TRANSACTION BALANCES ==========\n")

        for row in rows:
            print(dict(row))


def get_class_account_summary():

    query = text("""
        SELECT
            i.investor_code,
            i.investor_name,
            ga.account_code,
            ga.account_name,
            ga.account_type,
            jl.sub_account_code,
            gsa.sub_account_name,
            jl.dr_cr,
            COUNT(*) AS line_count,
            SUM(jl.amount) AS total_amount
        FROM journal_line jl
        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        JOIN investor i
            ON jl.investor_id = i.investor_id
        LEFT JOIN gl_account ga
            ON jl.account_code = ga.account_code
        LEFT JOIN gl_sub_account gsa
            ON jl.account_code = gsa.account_code
            AND jl.sub_account_code = gsa.sub_account_code
        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
        GROUP BY
            i.investor_code,
            i.investor_name,
            ga.account_code,
            ga.account_name,
            ga.account_type,
            jl.sub_account_code,
            gsa.sub_account_name,
            jl.dr_cr
        ORDER BY
            i.investor_code,
            ga.account_code,
            jl.sub_account_code,
            jl.dr_cr
    """)

    with engine.connect() as connection:
        rows = connection.execute(query).mappings().all()

        print("\n========== CLASS-WISE ACCOUNT SUMMARY ==========\n")

        for row in rows:
            print(dict(row))


if __name__ == "__main__":

    get_transaction_balances()

    get_class_account_summary()
