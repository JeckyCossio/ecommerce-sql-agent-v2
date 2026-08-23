import json
import os
import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import psycopg
import sqlparse
from dotenv import load_dotenv
from langchain.tools import tool

MAX_RESULT_ROWS = 100
QUERY_TIMEOUT_MILLISECONDS = 5_000

BLOCKED_SQL_KEYWORDS = {
    "ALTER",
    "CALL",
    "COMMENT",
    "COPY",
    "CREATE",
    "DELETE",
    "DO",
    "DROP",
    "EXECUTE",
    "GRANT",
    "INSERT",
    "MERGE",
    "PREPARE",
    "REFRESH",
    "REINDEX",
    "REVOKE",
    "TRUNCATE",
    "UPDATE",
    "VACUUM",
}


class ReadOnlyQueryError(ValueError):
    pass


def remove_sql_comments(sql_query: str) -> str:
    return sqlparse.format(sql_query, strip_comments=True).strip()


def validate_read_only_query(sql_query: str) -> str:
    cleaned_query = remove_sql_comments(sql_query)

    if not cleaned_query:
        raise ReadOnlyQueryError("The SQL query is empty.")

    parsed_statements = [
        statement
        for statement in sqlparse.parse(cleaned_query)
        if str(statement).strip()
    ]
    if len(parsed_statements) != 1:
        raise ReadOnlyQueryError("Only one SQL query is allowed at a time.")

    parsed_statement = parsed_statements[0]
    first_keyword_match = re.match(r"^\s*([A-Za-z]+)", cleaned_query)
    first_keyword = first_keyword_match.group(1).upper() if first_keyword_match else ""

    if parsed_statement.get_type() != "SELECT" and first_keyword not in {
        "SELECT",
        "WITH",
    }:
        raise ReadOnlyQueryError("Only SELECT or WITH queries are allowed.")

    uppercase_query = cleaned_query.upper()
    for blocked_keyword in BLOCKED_SQL_KEYWORDS:
        if re.search(rf"\b{blocked_keyword}\b", uppercase_query):
            raise ReadOnlyQueryError(f"{blocked_keyword} is not allowed.")

    if re.search(r"\bSELECT\b[\s\S]*\bINTO\b", uppercase_query):
        raise ReadOnlyQueryError("SELECT INTO is not allowed.")

    if re.search(
        r"\bFOR\s+(UPDATE|NO\s+KEY\s+UPDATE|SHARE|KEY\s+SHARE)\b",
        uppercase_query,
    ):
        raise ReadOnlyQueryError("Row locking is not allowed.")

    return cleaned_query.rstrip(";").strip()


def convert_value_to_json(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def execute_read_only_query(sql_query: str) -> dict[str, Any]:
    load_dotenv()
    read_only_database_url = os.getenv("DATABASE_URL")

    if not read_only_database_url:
        raise RuntimeError("DATABASE_URL is missing from the .env file.")

    validated_query = validate_read_only_query(sql_query)

    with psycopg.connect(read_only_database_url) as database_connection:
        database_connection.execute("SET TRANSACTION READ ONLY")
        database_connection.execute(
            f"SET LOCAL statement_timeout = {QUERY_TIMEOUT_MILLISECONDS}"
        )

        with database_connection.cursor() as database_cursor:
            database_cursor.execute(validated_query)
            column_names = [column.name for column in database_cursor.description or ()]
            query_rows = database_cursor.fetchmany(MAX_RESULT_ROWS + 1)

    result_was_truncated = len(query_rows) > MAX_RESULT_ROWS
    limited_rows = query_rows[:MAX_RESULT_ROWS]

    return {
        "columns": column_names,
        "rows": [
            [convert_value_to_json(value) for value in row] for row in limited_rows
        ],
        "row_count": len(limited_rows),
        "truncated": result_was_truncated,
    }


@tool(
    "query_database",
    description="Executa uma única consulta SQL somente leitura no banco do e-commerce.",
)
def query_database(sql_query: str) -> str:
    try:
        query_result = execute_read_only_query(sql_query)
        return json.dumps(query_result, ensure_ascii=False)
    except ReadOnlyQueryError as query_error:
        return f"Query rejected: {query_error}"
    except (psycopg.Error, RuntimeError) as database_error:
        error_message = str(database_error).splitlines()[0]
        return f"Database error: {error_message}"
