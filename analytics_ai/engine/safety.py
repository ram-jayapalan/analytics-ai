"""SQL Safety and AST Validation Guardrails.

Validates that generated SQL queries are safe, strictly read-only analytical queries
(SELECT, WITH/CTE, UNION) and rejects any destructive DDL/DML statements or command stacking.
Uses SQLGlot for Abstract Syntax Tree (AST) parsing and dialect verification.
"""
import sqlglot
from pydantic import BaseModel
from sqlglot import exp
from sqlglot.errors import ParseError


class SQLSecurityException(Exception):
    """Raised when an SQL query violates security guardrails."""


class SQLValidationResult(BaseModel):
    """Validated SQL query metadata."""

    is_safe: bool
    sanitized_sql: str
    tables_referenced: list[str]
    statement_type: str


# Disallowed AST expression node types (DDL, DML, administrative commands)
FORBIDDEN_EXPRESSIONS: tuple[type[exp.Expr], ...] = (
    exp.Drop,
    exp.Insert,
    exp.Delete,
    exp.Update,
    exp.Alter,
    exp.Command,
    exp.Create,
    exp.TruncateTable,
    exp.Pragma,
    exp.Commit,
    exp.Rollback,
    exp.Transaction,
)


def validate_sql(sql: str, dialect: str = "duckdb") -> SQLValidationResult:
    """Validates an SQL query against strict read-only safety guardrails using AST parsing.

    Args:
        sql: Raw SQL query string to validate.
        dialect: Target SQL dialect (default 'duckdb').

    Returns:
        SQLValidationResult with sanitized SQL and metadata.

    Raises:
        SQLSecurityException: If query violates safety rules or contains unauthorized commands.
    """
    cleaned_sql = sql.strip().rstrip(";")
    if not cleaned_sql:
        raise SQLSecurityException("Empty SQL query is not allowed.")

    # 1. Parse into AST statements
    try:
        parsed_statements = sqlglot.parse(cleaned_sql, read=dialect)
    except ParseError as e:
        raise SQLSecurityException(f"SQL syntax or dialect parse error: {e}") from e

    # Filter out empty statements that can happen with trailing semicolons or comments
    valid_statements = [stmt for stmt in parsed_statements if stmt is not None]

    if not valid_statements:
        raise SQLSecurityException("No valid SQL expression found.")

    # 2. Reject statement stacking (multiple queries separated by semicolons)
    if len(valid_statements) > 1:
        raise SQLSecurityException(
            f"Multiple SQL statements detected ({len(valid_statements)}). "
            "Stacked queries and semicolon chaining are strictly prohibited."
        )

    statement = valid_statements[0]

    # 3. Check statement root type - must be SELECT or WITH (CTE)
    # Note: A CTE statement in sqlglot has this as an exp.Select or exp.Union with a 'with' attribute
    if not isinstance(statement, (exp.Select, exp.Union)):
        raise SQLSecurityException(
            f"Unauthorized statement type: '{statement.key.upper()}'. "
            "Only read-only analytical queries (SELECT, WITH) are permitted."
        )

    # 4. Deep AST walk to detect forbidden DDL/DML operations anywhere in the tree
    for forbidden_type in FORBIDDEN_EXPRESSIONS:
        found_nodes = list(statement.find_all(forbidden_type))
        if found_nodes:
            node_name = forbidden_type.__name__.upper()
            raise SQLSecurityException(
                f"Prohibited SQL operation detected: '{node_name}'. "
                "Only read-only queries are allowed."
            )

    # 5. Extract referenced tables
    tables = [table.name.lower() for table in statement.find_all(exp.Table) if table.name]

    # 6. Generate formatted/normalized SQL in DuckDB dialect
    sanitized_sql = statement.sql(dialect=dialect)

    return SQLValidationResult(
        is_safe=True,
        sanitized_sql=sanitized_sql,
        tables_referenced=sorted(set(tables)),
        statement_type=statement.key.upper(),
    )
