import pytest

from agent.database_tool import ReadOnlyQueryError, validate_read_only_query


@pytest.mark.parametrize(
    "query",
    [
        "SELECT COUNT(*) FROM orders",
        "WITH totals AS (SELECT total_amount FROM orders) SELECT SUM(total_amount) FROM totals",
        "-- comentario\nSELECT name FROM products LIMIT 5;",
    ],
)
def test_accepts_read_only_queries(query: str) -> None:
    assert validate_read_only_query(query)


@pytest.mark.parametrize(
    "query",
    [
        "",
        "INSERT INTO categories (name) VALUES ('Teste')",
        "UPDATE products SET price = 1",
        "DELETE FROM orders",
        "DROP TABLE customers",
        "CREATE TABLE test (id integer)",
        "SELECT * INTO copied_orders FROM orders",
        "SELECT * FROM orders FOR UPDATE",
        "SELECT 1; SELECT 2",
        "WITH removed AS (DELETE FROM orders RETURNING *) SELECT * FROM removed",
    ],
)
def test_rejects_queries_that_can_change_state(query: str) -> None:
    with pytest.raises(ReadOnlyQueryError):
        validate_read_only_query(query)
