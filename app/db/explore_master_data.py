
from sqlalchemy import text

from app.db.database import engine


def get_transaction_types():

    query = text("""
        SELECT
            type_code,
            type_name
        FROM transaction_type
        ORDER BY type_code
    """)

    with engine.connect() as connection:
        result = connection.execute(query)

        print("\n========== TRANSACTION TYPES ==========\n")

        for row in result.mappings():
            print(dict(row))


def get_gl_accounts():

    query = text("""
        SELECT
            account_code,
            account_name,
            account_type
        FROM gl_account
        ORDER BY account_code
    """)

    with engine.connect() as connection:
        result = connection.execute(query)

        print("\n========== GL ACCOUNTS ==========\n")

        for row in result.mappings():
            print(dict(row))


def get_gl_sub_accounts():

    query = text("""
        SELECT
            account_code,
            sub_account_code,
            sub_account_name
        FROM gl_sub_account
        ORDER BY account_code, sub_account_code
    """)

    with engine.connect() as connection:
        result = connection.execute(query)

        print("\n========== GL SUB ACCOUNTS ==========\n")

        for row in result.mappings():
            print(dict(row))


if __name__ == "__main__":

    get_transaction_types()

    get_gl_accounts()

    get_gl_sub_accounts()
