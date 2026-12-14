
from sqlalchemy import text

from app.db.database import engine


def get_october_journal_lines():

    query = text("""
        SELECT
            jb.batch_code,
            jb.batch_date,
            jb.batch_type,
            jt.transaction_id,
            jt.type_code,
            tt.type_name,

            jl.line_id,
            jl.line_no,

            i.investor_code,
            i.investor_name,

            jl.account_code,
            ga.account_name,
            ga.account_type,

            jl.sub_account_code,
            gsa.sub_account_name,

            jl.security_id,
            s.security_name,

            jl.amount,
            jl.dr_cr,
            jl.comment

        FROM journal_line jl

        JOIN journal_transaction jt
            ON jl.transaction_id = jt.transaction_id

        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id

        LEFT JOIN transaction_type tt
            ON jt.type_code = tt.type_code

        LEFT JOIN investor i
            ON jl.investor_id = i.investor_id

        LEFT JOIN gl_account ga
            ON jl.account_code = ga.account_code

        LEFT JOIN gl_sub_account gsa
            ON jl.account_code = gsa.account_code
            AND jl.sub_account_code = gsa.sub_account_code

        LEFT JOIN security s
            ON jl.security_id = s.security_id

        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'

        ORDER BY
            jb.batch_date,
            jt.transaction_id,
            jl.line_no
    """)

    with engine.connect() as connection:

        result = connection.execute(query)

        print("\n========== OCTOBER 2026 JOURNAL LINES ==========\n")

        rows = result.mappings().all()

        print("Total journal lines:", len(rows))

        for row in rows:
            print(dict(row))


if __name__ == "__main__":

    get_october_journal_lines()
