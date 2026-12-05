"""End-to-End Analytics Pipeline Orchestrator.

Integrates:
1. Question & Semantic Graph Entity/Metric Resolution
2. Safe SQL Generation via LiteLLM & SQLGlot AST validation
3. Execution via QueryExecutor against DuckDB
4. Business Narrative & Visualization Recommendation via InsightSummarizer
"""

import logging
from pathlib import Path

from pydantic import BaseModel

from analytics_ai.engine.executor import QueryExecutor, QueryResult
from analytics_ai.engine.llm import LLMClient
from analytics_ai.engine.sql_generator import SQLGenerator, SQLPlan
from analytics_ai.engine.summarizer import BusinessInsight, InsightSummarizer
from analytics_ai.semantic.graph import SemanticGraph, get_semantic_graph

logger = logging.getLogger(__name__)


class PipelineResult(BaseModel):
    """End-to-end result containing all intermediate artifacts."""

    question: str
    sql_plan: SQLPlan
    query_result: QueryResult
    insight: BusinessInsight

    def to_markdown(self) -> str:
        """Formats the entire result into a beautiful markdown report."""
        chart_str = ""
        if self.insight.chart_recommendation:
            chart = self.insight.chart_recommendation
            chart_str = (
                f"\n### Recommended Visualization\n"
                f"- **Type**: `{chart.chart_type}`\n"
                f"- **Title**: {chart.title}\n"
                f"- **X-Axis**: `{chart.x_axis}` | **Y-Axis**: `{chart.y_axis}`\n"
                f"- *{chart.description}*\n"
            )

        findings_str = "\n".join(f"- {f}" for f in self.insight.key_findings)
        recs_str = "\n".join(f"- {r}" for r in self.insight.actionable_recommendations)

        return (
            f"## Analytics Report: {self.question}\n\n"
            f"### Executive Summary\n{self.insight.summary}\n\n"
            f"### Key Findings\n{findings_str}\n\n"
            f"### Recommendations\n{recs_str}\n"
            f"{chart_str}\n"
            f"### Executed SQL\n```sql\n{self.sql_plan.generated_sql}\n```\n"
            f"*{self.sql_plan.reasoning}* (Execution: {self.query_result.execution_time_ms} ms, {self.query_result.row_count} rows)\n"
        )


class AnalyticsPipeline:
    """Orchestrates end-to-end text-to-insight workflow."""

    def __init__(
        self,
        semantic_graph: SemanticGraph | None = None,
        llm_client: LLMClient | None = None,
        db_path: Path | str | None = None,
    ) -> None:
        self.llm = llm_client or LLMClient()
        self.semantic_graph = semantic_graph or get_semantic_graph()
        self.sql_generator = SQLGenerator(
            semantic_graph=self.semantic_graph,
            llm_client=self.llm,
        )
        self.executor = QueryExecutor(db_path=db_path)
        self.summarizer = InsightSummarizer(llm_client=self.llm)

    def run(self, question: str) -> PipelineResult:
        """Executes the complete pipeline for a user question.

        Args:
            question: Natural language analytics question.

        Returns:
            PipelineResult with SQL plan, executed data, and executive insights.
        """
        logger.info("Executing AnalyticsPipeline for question: '%s'", question)

        # 1. Generate safe, validated SQL plan
        sql_plan = self.sql_generator.generate_plan(question)

        # 2. Execute query safely against DuckDB
        query_result = self.executor.execute(sql_plan)

        # 3. Generate executive business insights and visualization spec
        insight = self.summarizer.summarize(
            question=question,
            query_result=query_result,
            reasoning=sql_plan.reasoning,
        )

        return PipelineResult(
            question=question,
            sql_plan=sql_plan,
            query_result=query_result,
            insight=insight,
        )
