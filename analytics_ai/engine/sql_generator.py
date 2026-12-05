"""Text-to-SQL Generator with Semantic & Ontology Context Injection.

Orchestrates the conversion of natural language questions into safe, validated DuckDB SQL
by leveraging the SemanticGraph to supply canonical schemas, metric formulas, and join paths.
"""

import re

from pydantic import BaseModel, Field

from analytics_ai.engine.llm import LLMClient
from analytics_ai.engine.safety import SQLValidationResult, validate_sql
from analytics_ai.semantic.graph import SemanticGraph, get_semantic_graph


class SQLPlan(BaseModel):
    """Generated and validated SQL query execution plan."""

    user_question: str
    generated_sql: str
    reasoning: str
    matched_entities: list[str] = Field(default_factory=list)
    matched_metrics: list[str] = Field(default_factory=list)
    validation: SQLValidationResult
    is_mock: bool = False


SQL_SYSTEM_PROMPT = """You are an expert Data Engineer and Analytics Text-to-SQL agent.
Your task is to write high-performance, accurate, and safe SQL queries for DuckDB based on the user's question.

CRITICAL RULES:
1. ONLY generate read-only queries (SELECT or WITH/CTE). NEVER use DROP, DELETE, UPDATE, INSERT, ALTER, or multiple commands.
2. ALWAYS use the provided Business Ontology Context (Ground Truth) for table names, column names, metric formulas, and join conditions.
3. NEVER hallucinate table joins. Follow the approved join paths strictly.
4. Output your answer with:
   - The SQL query enclosed in a single ```sql ... ``` code block.
   - A short explanation under '**Reasoning**:' explaining which metrics and joins were used.
5. In DuckDB, wrap any division in `ROUND(..., 2)` when calculating financial metrics or averages where appropriate.
"""


class SQLGenerator:
    """Generates and validates DuckDB SQL from natural language."""

    def __init__(
        self,
        semantic_graph: SemanticGraph | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        self.semantic_graph = semantic_graph or get_semantic_graph()
        self.llm = llm_client or LLMClient()

    def generate_plan(self, question: str) -> SQLPlan:
        """Translates a natural language question into a validated SQLPlan.

        Args:
            question: Natural language question from business user.

        Returns:
            SQLPlan containing SQL query, reasoning, and safety validation metadata.
        """
        # 1. Resolve matching metrics and entities from ontology
        matched_metrics, matched_entities = self.semantic_graph.resolve_terms_from_text(question)

        # Fallback: if no entities matched, provide full ontology context so LLM has base schema
        if not matched_entities:
            matched_entities = self.semantic_graph.ontology.entities

        # 2. Build minimal semantic context prompt
        context_str = self.semantic_graph.build_prompt_context(
            entities=matched_entities,
            metrics=matched_metrics,
        )

        user_prompt = (
            f"User Question: \"{question}\"\n\n"
            f"{context_str}\n\n"
            "Generate the optimal DuckDB SQL query to answer the question using the approved metrics and join paths."
        )

        # 3. Call LLM
        response = self.llm.complete(
            prompt=user_prompt,
            system_prompt=SQL_SYSTEM_PROMPT,
            temperature=0.0,
        )

        # 4. Extract SQL block and reasoning
        raw_sql = self._extract_sql(response.content)
        reasoning = self._extract_reasoning(response.content)

        # 5. Safety validation with SQLGlot AST check
        validation = validate_sql(raw_sql, dialect="duckdb")

        return SQLPlan(
            user_question=question,
            generated_sql=validation.sanitized_sql,
            reasoning=reasoning,
            matched_entities=[e.name for e in matched_entities],
            matched_metrics=[m.name for m in matched_metrics],
            validation=validation,
            is_mock=response.is_mock,
        )

    @staticmethod
    def _extract_sql(content: str) -> str:
        """Extracts SQL code from markdown code fences or raw string."""
        pattern = r"```sql\s*(.*?)\s*```"
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()

        # Fallback to generic ``` block
        generic_pattern = r"```\s*(.*?)\s*```"
        match_generic = re.search(generic_pattern, content, re.DOTALL)
        if match_generic:
            return match_generic.group(1).strip()

        return content.strip()

    @staticmethod
    def _extract_reasoning(content: str) -> str:
        """Extracts the reasoning paragraph from LLM output."""
        pattern = r"\*\*Reasoning\*\*:\s*(.*)"
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return "Generated query answering the business question."
