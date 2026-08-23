import getpass
import secrets
from pathlib import Path
from urllib.parse import quote

import psycopg
from dotenv import dotenv_values
from psycopg import sql

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_DIRECTORY / ".env"

DATABASE_NAME = "ecommerce_logistica"
ADMIN_USERNAME = "ecommerce_admin"
READER_USERNAME = "ecommerce_reader"


def build_database_url(username: str, password: str, database_name: str) -> str:
    encoded_username = quote(username, safe="")
    encoded_password = quote(password, safe="")
    return (
        f"postgresql://{encoded_username}:{encoded_password}"
        f"@localhost:5432/{database_name}"
    )


def create_or_update_user(
    connection: psycopg.Connection,
    username: str,
    password: str,
    read_only: bool,
) -> None:
    user_exists = connection.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s",
        (username,),
    ).fetchone()

    if user_exists:
        query = sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
            sql.Identifier(username),
            sql.Literal(password),
        )
    else:
        query = sql.SQL("CREATE ROLE {} WITH LOGIN PASSWORD {}").format(
            sql.Identifier(username),
            sql.Literal(password),
        )

    connection.execute(query)
    read_only_setting = "on" if read_only else "off"
    connection.execute(
        sql.SQL("ALTER ROLE {} SET default_transaction_read_only = {}").format(
            sql.Identifier(username),
            sql.Literal(read_only_setting),
        )
    )


def create_project_database(connection: psycopg.Connection) -> None:
    database_exists = connection.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (DATABASE_NAME,),
    ).fetchone()

    if database_exists:
        connection.execute(
            sql.SQL("ALTER DATABASE {} OWNER TO {}").format(
                sql.Identifier(DATABASE_NAME),
                sql.Identifier(ADMIN_USERNAME),
            )
        )
        return

    connection.execute(
        sql.SQL("CREATE DATABASE {} OWNER {}").format(
            sql.Identifier(DATABASE_NAME),
            sql.Identifier(ADMIN_USERNAME),
        )
    )


def save_environment_file(admin_password: str, reader_password: str) -> None:
    current_settings = dotenv_values(ENV_FILE) if ENV_FILE.exists() else {}
    environment_settings = {
        key: value or ""
        for key, value in current_settings.items()
        if key not in {"DATABASE_URL", "DATABASE_ADMIN_URL"}
    }
    environment_settings.setdefault("CHAT_MODEL", "")
    environment_settings["DATABASE_URL"] = build_database_url(
        READER_USERNAME,
        reader_password,
        DATABASE_NAME,
    )
    environment_settings["DATABASE_ADMIN_URL"] = build_database_url(
        ADMIN_USERNAME,
        admin_password,
        DATABASE_NAME,
    )
    environment_lines = [
        f"{key}={value}" for key, value in environment_settings.items()
    ] + [""]
    ENV_FILE.write_text("\n".join(environment_lines), encoding="utf-8")


def main() -> None:
    postgres_password = getpass.getpass("Senha local do usuário postgres: ")
    postgres_url = build_database_url("postgres", postgres_password, "postgres")
    admin_password = secrets.token_urlsafe(24)
    reader_password = secrets.token_urlsafe(24)

    with psycopg.connect(postgres_url, autocommit=True) as connection:
        create_or_update_user(
            connection,
            ADMIN_USERNAME,
            admin_password,
            read_only=False,
        )
        create_or_update_user(
            connection,
            READER_USERNAME,
            reader_password,
            read_only=True,
        )
        create_project_database(connection)

    save_environment_file(admin_password, reader_password)
    print(f"Banco '{DATABASE_NAME}' e usuários configurados.")
    print("As credenciais locais foram salvas no arquivo .env.")


if __name__ == "__main__":
    main()
