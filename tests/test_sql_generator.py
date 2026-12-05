"""Tests for Text-to-SQL Generator and LLM integration."""

from analytics_ai.data.db import get_connection
from analytics_ai.engine.llm import LLMClient
from analytics_ai.engine.sql_generator import SQLGenerator
from analytics_ai.semantic.graph import get_semantic_graph


def test_sql_generator_revenue_by_category():
    """Test generating SQL for 'revenue by category'."""
    generator = SQLGenerator()
    plan = generator.generate_plan("What was our revenue by product category?")

    assert plan.user_question == "What was our revenue by product category?"
    assert "net_revenue" in plan.matched_metrics or "revenue" in plan.generated_sql.lower()
    assert plan.validation.is_safe is True
    assert "category" in plan.generated_sql.lower()

    # Verify query runs safely against DuckDB
    conn = get_connection(read_only=True)
    try:
        rows = conn.execute(plan.generated_sql).fetchall()
        assert len(rows) > 0
    finally:
        conn.close()


def test_sql_generator_top_customers():
    """Test generating SQL for top customers."""
    generator = SQLGenerator()
    plan = generator.generate_plan("Who are our top 5 buyers by turnover?")

    assert plan.validation.is_safe is True
    assert "limit 5" in plan.generated_sql.lower()

    conn = get_connection(read_only=True)
    try:
        rows = conn.execute(plan.generated_sql).fetchall()
        assert len(rows) <= 5
    finally:
        conn.close()


def test_sql_generator_average_order_value():
    """Test generating SQL for average order value by region."""
    generator = SQLGenerator()
    plan = generator.generate_plan("Show average order value by customer region")

    assert plan.validation.is_safe is True
    assert "average_order_value" in plan.generated_sql.lower() or "region" in plan.generated_sql.lower()

    conn = get_connection(read_only=True)
    try:
        rows = conn.execute(plan.generated_sql).fetchall()
        assert len(rows) > 0
    finally:
        conn.close()


def test_llm_client_mock_mode():
    """Test LLM client fallback and deterministic mock responses."""
    client = LLMClient()
    resp = client.complete("What was our total turnover by region?")
    assert resp.is_mock is True
    assert len(resp.content) > 0
