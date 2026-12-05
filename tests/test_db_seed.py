"""Tests for Database Connection, Seeding, and Analytical Queries in DuckDB."""

import tempfile
from pathlib import Path

import pytest

from analytics_ai.data.db import execute_query, get_connection, list_tables
from analytics_ai.data.seed import seed_database


@pytest.fixture
def test_db_path():
    """Provides a temporary DuckDB database file path for isolated testing."""
    tmp_dir = tempfile.mkdtemp()
    path = Path(tmp_dir) / "test_analytics.duckdb"
    yield path
    # Cleanup after test
    if path.exists():
        path.unlink()
    wal_file = Path(str(path) + ".wal")
    if wal_file.exists():
        wal_file.unlink()
    Path(tmp_dir).rmdir()


def test_seed_database_creates_all_tables(test_db_path):
    """Verifies all expected analytical tables are created and populated."""
    seed_database(db_path=test_db_path, num_customers=20, num_orders=50)

    tables = list_tables(db_path=test_db_path)
    expected_tables = ["customers", "order_items", "orders", "products"]

    for table in expected_tables:
        assert table in tables, f"Expected table '{table}' was not created."


def test_table_row_counts_and_integrity(test_db_path):
    """Verifies row counts match seed parameters and relational integrity holds."""
    seed_database(db_path=test_db_path, num_customers=30, num_orders=100)

    cols, rows = execute_query("SELECT COUNT(*) FROM customers", db_path=test_db_path)
    assert rows[0][0] == 30

    cols, rows = execute_query("SELECT COUNT(*) FROM orders", db_path=test_db_path)
    assert rows[0][0] == 100

    cols, rows = execute_query("SELECT COUNT(*) FROM order_items", db_path=test_db_path)
    assert rows[0][0] >= 100  # At least 1 item per order

    # Verify no orphan order_items (every order_item points to a valid order)
    orphan_query = """
        SELECT COUNT(*)
        FROM order_items oi
        LEFT JOIN orders o ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
    """
    _, orphan_rows = execute_query(orphan_query, db_path=test_db_path)
    assert orphan_rows[0][0] == 0, "Found orphan order_items with invalid order_id!"


def test_analytical_aggregation_query(test_db_path):
    """Tests an analytical aggregation query joining 3 tables in DuckDB."""
    seed_database(db_path=test_db_path, num_customers=25, num_orders=60)

    query = """
        SELECT
            c.segment,
            COUNT(DISTINCT o.order_id) as order_count,
            ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) as total_revenue
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        GROUP BY c.segment
        HAVING order_count > 0
        ORDER BY total_revenue DESC
    """
    cols, rows = execute_query(query, db_path=test_db_path)

    assert cols == ["segment", "order_count", "total_revenue"]
    assert len(rows) > 0
    for row in rows:
        segment, count, revenue = row
        assert isinstance(segment, str)
        assert count > 0
        assert revenue > 0
