"""Tests for the Analytics AI MCP Server and Developer CLI."""

import pytest

from analytics_ai.cli import main as cli_main
from analytics_ai.mcp.server import (
    ask_business_question,
    execute_analytics_sql,
    generate_sql_only,
    inspect_ontology,
    mcp,
)


@pytest.mark.asyncio
async def test_mcp_tools_registered():
    """Verify all 4 expected tools are registered on the MCPServer instance."""
    tools = await mcp.list_tools()
    tool_names = {tool.name for tool in tools}
    assert {
        "ask_business_question",
        "inspect_ontology",
        "generate_sql_only",
        "execute_analytics_sql",
    }.issubset(tool_names)


def test_ask_business_question_tool():
    """Verify ask_business_question runs the full pipeline and returns structured output."""
    result = ask_business_question("What is our total revenue by product category?")
    assert result["question"] == "What is our total revenue by product category?"
    assert "SELECT" in result["sql"].upper()
    assert result["row_count"] > 0
    assert "insight" in result
    assert "markdown_report" in result


def test_inspect_ontology_overview_and_lookup():
    """Verify inspect_ontology returns overview, specific entity, metric, and not_found."""
    overview = inspect_ontology()
    assert overview["type"] == "overview"
    assert len(overview["entities"]) >= 4
    assert len(overview["metrics"]) >= 4

    entity = inspect_ontology("customers")
    assert entity["type"] == "entity"
    assert entity["entity"]["name"] == "customers"
    assert len(entity["relationships"]) >= 1

    metric = inspect_ontology("net_revenue")
    assert metric["type"] == "metric"
    assert metric["metric"]["name"] == "net_revenue"

    missing = inspect_ontology("nonexistent_xyz")
    assert missing["type"] == "not_found"


def test_generate_sql_only_tool():
    """Verify generate_sql_only returns validated SQL without executing it."""
    result = generate_sql_only("Show me top customers by revenue")
    assert result["is_safe"] is True
    assert "SELECT" in result["sql"].upper()
    assert len(result["tables_referenced"]) > 0


def test_execute_analytics_sql_tool():
    """Verify execute_analytics_sql runs safe queries and rejects unsafe ones."""
    ok = execute_analytics_sql("SELECT COUNT(*) AS total_orders FROM orders")
    assert ok["status"] == "success"
    assert ok["row_count"] == 1
    assert ok["data"][0]["total_orders"] > 0

    blocked = execute_analytics_sql("DROP TABLE customers")
    assert blocked["status"] == "rejected"
    assert "error" in blocked


def test_cli_smoke(capsys):
    """Verify CLI subcommands run cleanly."""
    cli_main(["ontology"])
    captured = capsys.readouterr()
    assert "Entities:" in captured.out
    assert "Metrics:" in captured.out
