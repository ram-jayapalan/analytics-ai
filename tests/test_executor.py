"""Tests for QueryExecutor against DuckDB."""

import pytest

from analytics_ai.engine.executor import QueryExecutor, QueryResult
from analytics_ai.engine.safety import SQLSecurityException


def test_query_executor_success():
    """Verify QueryExecutor runs valid queries and extracts structured records."""
    executor = QueryExecutor()
    result = executor.execute("SELECT status, count(*) as cnt FROM orders GROUP BY status ORDER BY cnt DESC")

    assert isinstance(result, QueryResult)
    assert result.row_count > 0
    assert result.columns == ["status", "cnt"]
    assert len(result.column_types) == 2
    assert result.execution_time_ms >= 0.0
    assert all("status" in row and "cnt" in row for row in result.data)
    assert result.validation is not None
    assert result.validation.is_safe is True


def test_query_executor_empty_result():
    """Verify QueryExecutor handles queries returning 0 rows."""
    executor = QueryExecutor()
    result = executor.execute("SELECT * FROM customers WHERE customer_id = -9999")

    assert result.row_count == 0
    assert result.data == []
    assert len(result.columns) > 0


def test_query_executor_rejects_unsafe_sql():
    """Verify QueryExecutor blocks unauthorized DDL/DML statements."""
    executor = QueryExecutor()

    with pytest.raises(SQLSecurityException):
        executor.execute("DROP TABLE customers")

    with pytest.raises(SQLSecurityException):
        executor.execute("DELETE FROM orders WHERE order_id = 1")

    with pytest.raises(SQLSecurityException):
        executor.execute("SELECT 1; DROP TABLE customers")
