"""Tests for InsightSummarizer and AnalyticsPipeline."""

from analytics_ai.engine.executor import QueryExecutor
from analytics_ai.engine.llm import LLMClient
from analytics_ai.engine.pipeline import AnalyticsPipeline, PipelineResult
from analytics_ai.engine.summarizer import BusinessInsight, InsightSummarizer


def test_summarizer_with_data():
    """Verify InsightSummarizer creates structured insights from query results."""
    executor = QueryExecutor()
    query_result = executor.execute(
        "SELECT p.category, ROUND(SUM(oi.quantity * oi.unit_price), 2) as revenue "
        "FROM order_items oi JOIN products p ON oi.product_id = p.product_id "
        "GROUP BY p.category ORDER BY revenue DESC LIMIT 3"
    )

    summarizer = InsightSummarizer(llm_client=LLMClient())
    insight = summarizer.summarize(
        question="What is the revenue by category?",
        query_result=query_result,
        reasoning="Aggregated revenue grouped by category.",
    )

    assert isinstance(insight, BusinessInsight)
    assert len(insight.summary) > 0
    assert len(insight.key_findings) > 0
    assert insight.chart_recommendation is not None
    assert insight.chart_recommendation.chart_type in ("bar", "table", "metric_card", "line", "pie")


def test_summarizer_empty_data():
    """Verify InsightSummarizer handles empty result sets gracefully."""
    executor = QueryExecutor()
    query_result = executor.execute("SELECT * FROM customers WHERE customer_id = -9999")

    summarizer = InsightSummarizer()
    insight = summarizer.summarize(
        question="Find customer -9999",
        query_result=query_result,
    )

    assert "no matching data" in insight.summary.lower()
    assert insight.chart_recommendation.chart_type == "table"


def test_analytics_pipeline_end_to_end():
    """Verify AnalyticsPipeline runs full question-to-insight lifecycle."""
    pipeline = AnalyticsPipeline()
    result = pipeline.run("What is our total revenue by product category?")

    assert isinstance(result, PipelineResult)
    assert result.question == "What is our total revenue by product category?"
    assert result.sql_plan.validation.is_safe is True
    assert result.query_result.row_count > 0
    assert len(result.insight.summary) > 0
    assert result.insight.chart_recommendation is not None

    # Test markdown report generation
    markdown_report = result.to_markdown()
    assert "## Analytics Report" in markdown_report
    assert "### Executive Summary" in markdown_report
    assert "### Executed SQL" in markdown_report
    assert "### Recommended Visualization" in markdown_report
