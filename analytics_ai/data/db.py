"""DuckDB Database Connection & Query Execution Helper.

Provides connection handling, schema reflection, and query execution for DuckDB.
"""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import duckdb

from analytics_ai.config import settings


def get_connection(db_path: Path | str | None = None, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Creates a new DuckDB connection to the target database.

    Args:
        db_path: Path to the duckdb file. Defaults to settings.duckdb_path.
        read_only: If True, opens connection in read-only mode.

    Returns:
        A DuckDB connection object.
    """
    if db_path is None:
        target_path = settings.get_absolute_duckdb_path()
    else:
        target_path = Path(db_path)

    # Ensure parent directory exists if writing to file
    if not read_only and target_path != Path(":memory:"):
        target_path.parent.mkdir(parents=True, exist_ok=True)

    return duckdb.connect(database=str(target_path), read_only=read_only)


@contextmanager
def db_cursor(db_path: Path | str | None = None, read_only: bool = False) -> Generator[duckdb.DuckDBPyConnection, None, None]:
    """Context manager for cleanly acquiring and closing DuckDB connections.

    Usage:
        with db_cursor() as conn:
            results = conn.execute("SELECT * FROM customers").fetchall()
    """
    conn = get_connection(db_path=db_path, read_only=read_only)
    try:
        yield conn
    finally:
        conn.close()


def execute_query(
    sql: str,
    db_path: Path | str | None = None,
    read_only: bool = True,
) -> tuple[list[str], list[tuple]]:
    """Executes a SQL query and returns column names and row tuples.

    Args:
        sql: The SQL query to run.
        db_path: Optional path to the database file.
        read_only: Run in read-only mode (default True for safety).

    Returns:
        tuple of (column_names, rows)
    """
    with db_cursor(db_path=db_path, read_only=read_only) as conn:
        rel = conn.execute(sql)
        columns = [desc[0] for desc in rel.description] if rel.description else []
        rows = rel.fetchall()
        return columns, rows


def list_tables(db_path: Path | str | None = None) -> list[str]:
    """Returns a list of user tables in the database."""
    with db_cursor(db_path=db_path, read_only=True) as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
        ).fetchall()
        return [row[0] for row in rows]
