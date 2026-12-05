"""Model Context Protocol (MCP) Server for Analytics AI.

Exposes the semantic layer, Text-to-SQL generator, safe DuckDB executor,
and business insight summarizer as standard MCP tools.
"""

from typing import Any

from mcp.server.mcpserver import MCPServer

from analytics_ai.engine.executor import QueryExecutor
from analytics_ai.engine.pipeline import AnalyticsPipeline
from analytics_ai.engine.safety import SQLSecurityException
from analytics_ai.engine.sql_generator import SQLGenerator
from analytics_ai.semantic.graph import get_semantic_graph

mcp = MCPServer("AnalyticsAI")


@mcp.tool()
def ask_business_question(question: str) -> dict[str, Any]:
    """Answer a plain-English business question using the full analytics pipeline.

    Runs semantic resolution, safe DuckDB SQL generation, query execution,
    and returns an executive summary, key findings, and a chart recommendation.
    """
    pipeline = AnalyticsPipeline()
    result = pipeline.run(question)
    return {
        "question": result.question,
        "sql": result.sql_plan.generated_sql,
        "reasoning": result.sql_plan.reasoning,
        "matched_entities": result.sql_plan.matched_entities,
        "matched_metrics": result.sql_plan.matched_metrics,
        "row_count": result.query_result.row_count,
        "execution_time_ms": result.query_result.execution_time_ms,
        "columns": result.query_result.columns,
        "data": result.query_result.data,
        "insight": result.insight.model_dump(),
        "markdown_report": result.to_markdown(),
    }


@mcp.tool()
def inspect_ontology(entity_or_metric: str | None = None) -> dict[str, Any]:
    """Inspect the business ontology, entities, relationships, and metrics.

    If `entity_or_metric` is provided, returns detailed information for that
    specific entity or metric. Otherwise, returns a complete glossary overview.
    """
    graph = get_semantic_graph()
    ontology = graph.ontology

    if entity_or_metric:
        entity = graph.get_entity(entity_or_metric)
        if entity:
            relationships = [
                rel.model_dump()
                for rel in ontology.relationships
                if rel.source_entity == entity.name or rel.target_entity == entity.name
            ]
            return {
                "type": "entity",
                "entity": entity.model_dump(),
                "relationships": relationships,
            }

        metric = graph.get_metric(entity_or_metric)
        if metric:
            return {
                "type": "metric",
                "metric": metric.model_dump(),
            }

        return {
            "type": "not_found",
            "message": f"No entity or metric found matching '{entity_or_metric}'.",
        }

    return {
        "type": "overview",
        "entities": [
            {"name": e.name, "table": e.table, "description": e.description}
            for e in ontology.entities
        ],
        "metrics": [
            {
                "name": m.name,
                "description": m.description,
                "formula": m.formula,
                "synonyms": m.synonyms,
            }
            for m in ontology.metrics
        ],
        "relationships": [
            {
                "source": r.source_entity,
                "target": r.target_entity,
                "join_condition": r.join_condition,
                "join_type": r.join_type,
            }
            for r in ontology.relationships
        ],
    }


@mcp.tool()
def generate_sql_only(question: str) -> dict[str, Any]:
    """Generate and validate DuckDB SQL for a question without executing it."""
    generator = SQLGenerator()
    plan = generator.generate_plan(question)
    return {
        "question": plan.user_question,
        "sql": plan.generated_sql,
        "reasoning": plan.reasoning,
        "matched_entities": plan.matched_entities,
        "matched_metrics": plan.matched_metrics,
        "is_safe": plan.validation.is_safe,
        "tables_referenced": plan.validation.tables_referenced,
    }


@mcp.tool()
def execute_analytics_sql(sql: str) -> dict[str, Any]:
    """Execute a read-only analytical SQL query directly against DuckDB.

    Rejects any non-SELECT/WITH statements or DDL/DML commands via SQLGlot AST validation.
    """
    executor = QueryExecutor()
    try:
        result = executor.execute(sql)
        return {
            "status": "success",
            "sql": result.sql,
            "columns": result.columns,
            "column_types": result.column_types,
            "row_count": result.row_count,
            "execution_time_ms": result.execution_time_ms,
            "data": result.data,
        }
    except SQLSecurityException as exc:
        return {
            "status": "rejected",
            "error": str(exc),
        }


def main() -> None:
    """Run the Analytics AI MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
