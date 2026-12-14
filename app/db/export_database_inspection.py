
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import pandas as pd
from sqlalchemy import inspect, text

from app.db.database import engine


# Project folders
BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_DIR = BASE_DIR / "reports" / "database_inspection"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def export_database():

    inspector = inspect(engine)

    # Get all database table names
    table_names = inspector.get_table_names()

    print("\n========== DATABASE INSPECTION ==========\n")
    print("Total tables found:", len(table_names))
    print("Tables:", table_names)

    schema_columns = []
    foreign_keys = []
    table_summary = []

    csv_files = []

    with engine.connect() as connection:

        for table_name in table_names:

            print(f"\nInspecting table: {table_name}")

            # Get column information
            columns = inspector.get_columns(table_name)

            primary_key = inspector.get_pk_constraint(table_name)

            pk_columns = primary_key.get("constrained_columns") or []

            for column in columns:

                schema_columns.append({
                    "table_name": table_name,
                    "column_name": column["name"],
                    "data_type": str(column["type"]),
                    "nullable": column["nullable"],
                    "primary_key": column["name"] in pk_columns
                })

            # Get foreign keys
            table_foreign_keys = inspector.get_foreign_keys(table_name)

            for fk in table_foreign_keys:

                foreign_keys.append({
                    "table_name": table_name,
                    "constraint_name": fk.get("name"),
                    "columns": str(fk.get("constrained_columns")),
                    "referenced_table": fk.get("referred_table"),
                    "referenced_columns": str(
                        fk.get("referred_columns")
                    )
                })

            # Export every record from this table
            query = text(f"SELECT * FROM `{table_name}`")

            df = pd.read_sql_query(query, connection)

            # Save table records as CSV
            csv_path = OUTPUT_DIR / f"{table_name}.csv"

            df.to_csv(
                csv_path,
                index=False,
                encoding="utf-8-sig"
            )

            csv_files.append(csv_path)

            table_summary.append({
                "table_name": table_name,
                "total_rows": len(df),
                "total_columns": len(df.columns)
            })

            print("Rows exported:", len(df))
            print("Columns:", len(df.columns))

    # Create schema DataFrames
    schema_df = pd.DataFrame(schema_columns)
    foreign_keys_df = pd.DataFrame(foreign_keys)
    summary_df = pd.DataFrame(table_summary)

    # Create one Excel workbook containing schema information
    schema_file = OUTPUT_DIR / "database_schema_report.xlsx"

    with pd.ExcelWriter(schema_file, engine="openpyxl") as writer:

        summary_df.to_excel(
            writer,
            sheet_name="Table_Summary",
            index=False
        )

        schema_df.to_excel(
            writer,
            sheet_name="Columns",
            index=False
        )

        foreign_keys_df.to_excel(
            writer,
            sheet_name="Foreign_Keys",
            index=False
        )

    # Create one ZIP containing all CSV files and schema report
    zip_path = BASE_DIR / "database_inspection.zip"

    with ZipFile(zip_path, "w", ZIP_DEFLATED) as zip_file:

        for file_path in csv_files:
            zip_file.write(
                file_path,
                arcname=file_path.name
            )

        zip_file.write(
            schema_file,
            arcname=schema_file.name
        )

    print("\n========== EXPORT COMPLETED ==========\n")
    print("Total tables:", len(table_names))
    print("Output folder:", OUTPUT_DIR)
    print("Schema report:", schema_file)
    print("ZIP file:", zip_path)


if __name__ == "__main__":
    export_database()
