"""Business Insight Summarizer & Visualization Recommender.

Translates tabular analytical query results into executive summaries, key trends,
and declarative chart specifications (Vega-Lite / Chart.js compatible) for client rendering.
"""

import json
import logging
import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from analytics_ai.engine.executor import QueryResult
from analytics_ai.engine.llm import LLMClient

logger = logging.getLogger(__name__)


ChartType = Literal["bar", "line", "pie", "scatter", "table", "metric_card"]


class ChartRecommendation(BaseModel):
    """Declarative specification for frontend chart rendering."""

    chart_type: ChartType = "table"
    title: str = ""
    x_axis: str | None = None
    y_axis: str | None = None
    description: str = ""
    options: dict[str, Any] = Field(default_factory=dict)


class BusinessInsight(BaseModel):
    """Executive narrative and visualization recommendation."""

    summary: str
    key_findings: list[str] = Field(default_factory=list)
    actionable_recommendations: list[str] = Field(default_factory=list)
    chart_recommendation: ChartRecommendation | None = None
    is_mock: bool = False


SUMMARIZER_SYSTEM_PROMPT = """You are an executive Analytics Advisor and Business Intelligence Director.
Your job is to interpret raw database query results into clear, concise, and actionable business insights.

CRITICAL GUIDELINES:
1. Ground your insights strictly in the provided query results. DO NOT hallucinate numbers, dates, or trends not in the data.
2. Structure your output strictly as a valid JSON object matching the following schema:
{
  "summary": "1-2 sentences executive summary highlighting the primary takeaway.",
  "key_findings": [
    "Key metric or comparison #1",
    "Key metric or comparison #2"
  ],
  "actionable_recommendations": [
    "Practical recommendation #1 based on the numbers"
  ],
  "chart_recommendation": {
    "chart_type": "bar" | "line" | "pie" | "scatter" | "table" | "metric_card",
    "title": "Clean, descriptive chart title",
    "x_axis": "column_name for X axis (if applicable)",
    "y_axis": "column_name for Y axis (if applicable)",
    "description": "Why this visualization is best suited for this data"
  }
}
3. Choose the appropriate chart_type:
   - "metric_card" for single scalar values (e.g., total revenue).
   - "bar" for categorical comparisons (e.g., revenue by category, top customers).
   - "line" for time-series trends (e.g., daily/monthly orders).
   - "pie" for proportional composition (few categories <= 6).
   - "table" for multi-dimensional or complex data.
4. Output ONLY the JSON block inside ```json ... ```.
"""


class InsightSummarizer:
    """Summarizes query results and recommends visualizations."""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm = llm_client or LLMClient()

    def summarize(
        self,
        question: str,
        query_result: QueryResult,
        reasoning: str = "",
    ) -> BusinessInsight:
        """Generates executive insights and chart specs from question and results.

        Args:
            question: Original business question.
            query_result: The executed QueryResult from DuckDB.
            reasoning: Optional reasoning from the SQL generator.

        Returns:
            BusinessInsight object.
        """
        # Handle empty results
        if not query_result.data or query_result.row_count == 0:
            return BusinessInsight(
                summary="The query executed successfully but returned no matching data.",
                key_findings=["No records met the specified criteria."],
                actionable_recommendations=["Verify date ranges or filters in the request."],
                chart_recommendation=ChartRecommendation(
                    chart_type="table",
                    title="No Data Returned",
                    description="No records available to visualize.",
                ),
                is_mock=False,
            )

        # Cap preview data to avoid exceeding context limits
        preview_data = query_result.data[:50]

        prompt = (
            f"User Question: {question}\n\n"
            f"SQL Query Executed:\n{query_result.sql}\n\n"
            f"SQL Plan Reasoning: {reasoning}\n\n"
            f"Result Summary:\n- Total Rows: {query_result.row_count}\n"
            f"- Columns: {', '.join(query_result.columns)}\n"
            f"- Execution Latency: {query_result.execution_time_ms} ms\n\n"
            f"Data Sample (up to 50 rows):\n{json.dumps(preview_data, indent=2, default=str)}\n\n"
            "Generate the executive insight JSON according to instructions."
        )

        response = self.llm.complete(
            prompt=prompt,
            system_prompt=SUMMARIZER_SYSTEM_PROMPT,
            temperature=0.2,
        )

        # Parse JSON from response
        return self._parse_insight_response(
            content=response.content,
            query_result=query_result,
            is_mock=response.is_mock,
        )

    def _parse_insight_response(
        self,
        content: str,
        query_result: QueryResult,
        is_mock: bool,
    ) -> BusinessInsight:
        """Extracts JSON and instantiates BusinessInsight with fallback."""
        json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
        raw_json = json_match.group(1) if json_match else content.strip()

        try:
            parsed = json.loads(raw_json)
            chart_data = parsed.get("chart_recommendation")
            chart_rec = ChartRecommendation(**chart_data) if chart_data else None

            return BusinessInsight(
                summary=parsed.get("summary", "Query execution analysis complete."),
                key_findings=parsed.get("key_findings", []),
                actionable_recommendations=parsed.get("actionable_recommendations", []),
                chart_recommendation=chart_rec,
                is_mock=is_mock,
            )
        except Exception as e:
            logger.warning("Failed to parse insight JSON (%s); building deterministic fallback.", e)
            return self._build_heuristic_insight(query_result, is_mock=is_mock)

    def _build_heuristic_insight(
        self,
        query_result: QueryResult,
        is_mock: bool = True,
    ) -> BusinessInsight:
        """Heuristic/deterministic fallback insight generator."""
        cols = query_result.columns
        rows = query_result.data
        row_count = len(rows)

        # Single row scalar
        if row_count == 1 and len(cols) <= 2:
            first_row = rows[0]
            val_strs = [f"{k}: {v}" for k, v in first_row.items()]
            return BusinessInsight(
                summary=f"Analysis computed aggregate value: {', '.join(val_strs)}.",
                key_findings=[f"{k} is {v}" for k, v in first_row.items()],
                actionable_recommendations=["Monitor this metric against weekly historical targets."],
                chart_recommendation=ChartRecommendation(
                    chart_type="metric_card",
                    title="Metric Summary",
                    y_axis=cols[-1],
                    description="Single value KPI metric card.",
                ),
                is_mock=is_mock,
            )

        # Categorical table (e.g. category, revenue)
        x_col = cols[0]
        y_col = cols[1] if len(cols) > 1 else cols[0]
        top_item = rows[0] if rows else {}
        top_name = top_item.get(x_col, "Top item")
        top_val = top_item.get(y_col, "")

        findings = [f"Found {row_count} records across {x_col}."]
        if top_val:
            findings.append(f"Leader is '{top_name}' with {y_col} of {top_val}.")

        return BusinessInsight(
            summary=f"Query returned {row_count} records analyzing {y_col} across {x_col}.",
            key_findings=findings,
            actionable_recommendations=[f"Focus operational resources on optimizing performance in top {x_col} cohorts."],
            chart_recommendation=ChartRecommendation(
                chart_type="bar" if row_count <= 20 else "table",
                title=f"{y_col.replace('_', ' ').title()} by {x_col.replace('_', ' ').title()}",
                x_axis=x_col,
                y_axis=y_col,
                description=f"Bar chart ranking {y_col} across {x_col}.",
            ),
            is_mock=is_mock,
        )
