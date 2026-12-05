"""Query Execution Engine for Analytics AI.

Executes validated SQL plans safely against DuckDB, capturing structured
records, column types, row counts, and execution latency.
"""

import time
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from analytics_ai.data.db import get_connection
from analytics_ai.engine.safety import SQLValidationResult, validate_sql
from analytics_ai.engine.sql_generator import SQLPlan


class QueryResult(BaseModel):
    """Structured query execution result from DuckDB."""

    sql: str
    columns: list[str] = Field(default_factory=list)
    column_types: list[str] = Field(default_factory=list)
    data: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    execution_time_ms: float = 0.0
    validation: SQLValidationResult | None = None


class QueryExecutor:
    """Safe DuckDB query executor."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        self.db_path = db_path

    def execute(self, query: str | SQLPlan) -> QueryResult:
        """Executes a SQL query or SQLPlan against DuckDB.

        Args:
            query: Either a SQL string or a validated SQLPlan object.

        Returns:
            QueryResult containing columns, types, records, and execution metadata.

        Raises:
            SQLSecurityException: If query violates read-only safety rules.
            Exception: If DuckDB execution fails due to runtime/syntax errors.
        """
        if isinstance(query, SQLPlan):
            sql_to_run = query.generated_sql
            validation_result = query.validation
        else:
            validation_result = validate_sql(query)
            sql_to_run = validation_result.sanitized_sql

        start_time = time.perf_counter()
        conn = get_connection(db_path=self.db_path, read_only=True)
        try:
            cursor = conn.cursor()
            cursor.execute(sql_to_run)

            # Extract column names and types from description
            description = cursor.description or []
            columns = [col[0] for col in description]
            column_types = [str(col[1]) for col in description]

            rows = cursor.fetchall()
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)

            # Convert row tuples into list of dictionaries
            data = [dict(zip(columns, row, strict=False)) for row in rows]

            return QueryResult(
                sql=sql_to_run,
                columns=columns,
                column_types=column_types,
                data=data,
                row_count=len(data),
                execution_time_ms=execution_time_ms,
                validation=validation_result,
            )
        finally:
            conn.close()
