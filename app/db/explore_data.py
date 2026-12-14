
from sqlalchemy import text

from app.db.database import engine


def get_fund_details():

    query = text("""
        SELECT
            f.fund_id,
            f.fund_code,
            f.fund_name,
            f.inception_date,
            f.status,
            le.entity_name,
            le.base_currency
        FROM fund f
        JOIN legal_entity le
            ON f.entity_id = le.entity_id
        ORDER BY f.fund_id
    """)

    with engine.connect() as connection:

        result = connection.execute(query)

        print("\n========== FUND DETAILS ==========\n")

        for row in result.mappings():
            print(dict(row))


def get_investor_details():

    query = text("""
        SELECT
            investor_id,
            fund_id,
            investor_code,
            investor_name,
            currency,
            launch_date,
            close_date,
            status
        FROM investor
        ORDER BY fund_id, investor_id
    """)

    with engine.connect() as connection:

        result = connection.execute(query)

        print("\n========== INVESTOR DETAILS ==========\n")

        for row in result.mappings():
            print(dict(row))


if __name__ == "__main__":

    get_fund_details()

    get_investor_details()
