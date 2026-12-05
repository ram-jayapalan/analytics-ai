"""Tests for SQL Safety and AST Validation Guardrails."""

import pytest
from analytics_ai.engine.safety import (
    SQLSecurityException,
    validate_sql,
)


def test_valid_select_query():
    """Valid SELECT queries should pass validation."""
    sql = "SELECT customer_id, name, email FROM customers WHERE region = 'North America';"
    result = validate_sql(sql)
    assert result.is_safe is True
    assert "customers" in result.tables_referenced
    assert result.statement_type == "SELECT"


def test_valid_cte_with_query():
    """Valid Common Table Expressions (WITH ... SELECT) should pass."""
    sql = """
    WITH regional_sales AS (
        SELECT c.region, SUM(oi.quantity * oi.unit_price) AS rev
        FROM customers c
        JOIN orders o ON c.customer_id = o.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        GROUP BY c.region
    )
    SELECT region, rev FROM regional_sales WHERE rev > 1000;
    """
    result = validate_sql(sql)
    assert result.is_safe is True
    assert "customers" in result.tables_referenced
    assert "orders" in result.tables_referenced
    assert "order_items" in result.tables_referenced


def test_reject_drop_table():
    """DROP TABLE statements must be immediately rejected."""
    sql = "DROP TABLE customers;"
    with pytest.raises(SQLSecurityException, match="Unauthorized statement type|Prohibited SQL operation"):
        validate_sql(sql)


def test_reject_delete_statement():
    """DELETE statements must be blocked."""
    sql = "DELETE FROM orders WHERE status = 'cancelled';"
    with pytest.raises(SQLSecurityException, match="Unauthorized statement type|Prohibited SQL operation"):
        validate_sql(sql)


def test_reject_insert_statement():
    """INSERT statements must be blocked."""
    sql = "INSERT INTO customers (customer_id, name) VALUES (999, 'Hacker');"
    with pytest.raises(SQLSecurityException, match="Unauthorized statement type|Prohibited SQL operation"):
        validate_sql(sql)


def test_reject_update_statement():
    """UPDATE statements must be blocked."""
    sql = "UPDATE products SET unit_price = 0 WHERE product_id = 1;"
    with pytest.raises(SQLSecurityException, match="Unauthorized statement type|Prohibited SQL operation"):
        validate_sql(sql)


def test_reject_alter_table():
    """ALTER TABLE statements must be blocked."""
    sql = "ALTER TABLE customers DROP COLUMN email;"
    with pytest.raises(SQLSecurityException, match="Unauthorized statement type|Prohibited SQL operation"):
        validate_sql(sql)


def test_reject_statement_stacking_semicolon_chaining():
    """Multiple commands separated by semicolons must be rejected."""
    sql = "SELECT * FROM customers; DROP TABLE orders;"
    with pytest.raises(SQLSecurityException, match="Multiple SQL statements detected"):
        validate_sql(sql)


def test_reject_hidden_dml_in_subquery():
    """Disallowed commands hidden inside subqueries must be caught by AST traversal."""
    sql = "SELECT * FROM (DELETE FROM orders RETURNING *);"
    with pytest.raises(SQLSecurityException, match="Prohibited SQL operation|syntax or dialect parse error"):
        validate_sql(sql)


def test_reject_empty_or_whitespace_query():
    """Empty queries should be caught cleanly."""
    with pytest.raises(SQLSecurityException, match="Empty SQL query"):
        validate_sql("   ;   ")
