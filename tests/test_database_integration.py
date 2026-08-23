import os
from pathlib import Path

import psycopg
import pytest
import sqlparse
from dotenv import load_dotenv

from agent.database_tool import execute_read_only_query

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
DATABASE_URL = os.getenv("DATABASE_URL")

pytestmark = pytest.mark.integration


def require_database():
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL nao configurada")
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=2):
            pass
    except psycopg.Error:
        pytest.skip("PostgreSQL local indisponivel")
    return DATABASE_URL


def test_seeded_database_counts():
    require_database()

    result = execute_read_only_query(
        "SELECT (SELECT COUNT(*) FROM customers) AS customers, "
        "(SELECT COUNT(*) FROM products) AS products, "
        "(SELECT COUNT(*) FROM orders) AS orders"
    )

    assert result["rows"] == [[200, 50, 1_000]]


def test_database_role_blocks_writes_even_without_tool_validation():
    database_url = require_database()

    with psycopg.connect(database_url) as connection, pytest.raises(psycopg.Error):
        connection.execute("INSERT INTO categories (name) VALUES ('Bloqueada')")


def test_all_business_queries_execute():
    database_url = require_database()
    sql_text = (PROJECT_ROOT / "database" / "business_queries.sql").read_text(
        encoding="utf-8"
    )
    statements = sqlparse.split(sql_text)

    assert len(statements) == 10
    with psycopg.connect(database_url) as connection:
        for statement in statements:
            rows = connection.execute(statement).fetchall()
            assert rows


def test_required_views_are_queryable():
    database_url = require_database()

    with psycopg.connect(database_url) as connection:
        order_count = connection.execute(
            "SELECT COUNT(*) FROM vw_order_summary"
        ).fetchone()
        delivery_count = connection.execute(
            "SELECT COUNT(*) FROM vw_delivery_performance"
        ).fetchone()

    assert order_count == (1_000,)
    assert delivery_count and delivery_count[0] > 0
