
from sqlalchemy import inspect

from app.db.database import engine


def inspect_database_schema():

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    print("\n========== DATABASE TABLES ==========\n")

    for table in tables:

        print(f"\nTable Name: {table}")
        print("-" * 50)

        columns = inspector.get_columns(table)

        for column in columns:

            print(
                f"Column: {column['name']} | "
                f"Type: {column['type']} | "
                f"Nullable: {column['nullable']}"
            )

        primary_keys = inspector.get_pk_constraint(table)

        print("Primary Keys:", primary_keys["constrained_columns"])


if __name__ == "__main__":
    inspect_database_schema()
