import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
DATABASE_DIRECTORY = PROJECT_DIRECTORY / "database"
DATABASE_FILES = (
    "schema.sql",
    "seed.sql",
    "views.sql",
    "indexes.sql",
    "permissions.sql",
)


def run_sql_file(database_connection, file_name):
    sql_content = (DATABASE_DIRECTORY / file_name).read_text(encoding="utf-8")
    database_connection.execute(sql_content)
    database_connection.commit()
    print(f"Aplicado: database/{file_name}")


def tables_already_exist(database_connection) -> bool:
    query_result = database_connection.execute(
        "SELECT to_regclass('public.orders')"
    ).fetchone()
    return bool(query_result and query_result[0])


def validate_seed_data(database_connection):
    expected_row_counts = {
        "categories": 5,
        "customers": 200,
        "products": 50,
        "orders": 1_000,
        "payments": 1_000,
    }

    for table_name, expected_count in expected_row_counts.items():
        count_result = database_connection.execute(
            f"SELECT COUNT(*) FROM {table_name}"
        ).fetchone()
        actual_count = count_result[0] if count_result else 0

        if actual_count != expected_count:
            raise RuntimeError(
                f"{table_name} possui {actual_count} registros; "
                f"eram esperados {expected_count}."
            )

    print("Estrutura e dados principais validados.")


def main() -> None:
    load_dotenv(PROJECT_DIRECTORY / ".env")
    admin_database_url = os.getenv("DATABASE_ADMIN_URL")

    if not admin_database_url:
        raise RuntimeError(
            "DATABASE_ADMIN_URL não foi definida. Execute "
            "'python -m scripts.create_database' primeiro."
        )

    with psycopg.connect(admin_database_url) as database_connection:
        for file_name in DATABASE_FILES:
            if file_name == "schema.sql" and tables_already_exist(database_connection):
                print("Ignorado: database/schema.sql (tabelas já existentes)")
                continue
            run_sql_file(database_connection, file_name)

        validate_seed_data(database_connection)


if __name__ == "__main__":
    main()
