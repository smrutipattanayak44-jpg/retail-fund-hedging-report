
from sqlalchemy import text

from app.db.database import engine


def get_october_batches():

    query = text("""
        SELECT
            jb.batch_id,
            jb.fund_id,
            jb.period_code,
            jb.batch_code,
            jb.batch_date,
            jb.batch_type,
            jb.description,
            jb.status,
            COUNT(jt.transaction_id) AS transaction_count
        FROM journal_batch jb
        LEFT JOIN journal_transaction jt
            ON jb.batch_id = jt.batch_id
        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
        GROUP BY
            jb.batch_id,
            jb.fund_id,
            jb.period_code,
            jb.batch_code,
            jb.batch_date,
            jb.batch_type,
            jb.description,
            jb.status
        ORDER BY jb.batch_date, jb.batch_id
    """)

    with engine.connect() as connection:
        result = connection.execute(query)

        print("\n========== OCTOBER 2026 JOURNAL BATCHES ==========\n")

        for row in result.mappings():
            print(dict(row))


def get_october_transactions():

    query = text("""
        SELECT
            jb.period_code,
            jb.batch_code,
            jt.transaction_id,
            jt.batch_id,
            jt.transaction_date,
            jt.type_code,
            tt.type_name,
            jt.reference,
            jt.memo,
            jt.currency,
            jt.quantity,
            jt.price
        FROM journal_transaction jt
        JOIN journal_batch jb
            ON jt.batch_id = jb.batch_id
        LEFT JOIN transaction_type tt
            ON jt.type_code = tt.type_code
        WHERE jb.fund_id = 1
          AND jb.period_code = '202610'
        ORDER BY jt.transaction_date, jt.transaction_id
    """)

    with engine.connect() as connection:
        result = connection.execute(query)

        print("\n========== OCTOBER 2026 TRANSACTIONS ==========\n")

        for row in result.mappings():
            print(dict(row))


if __name__ == "__main__":

    get_october_batches()

    get_october_transactions()
