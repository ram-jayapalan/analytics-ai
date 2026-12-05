"""Application Configuration Module.

Loads and validates environment variables using Pydantic Settings.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings schema."""

    # Project paths
    project_root: Path = Path(__file__).resolve().parent.parent
    duckdb_path: Path = Path("data/analytics.duckdb")

    # Logging
    log_level: str = "INFO"

    # LLM Settings (used in subsequent milestones)
    gemini_api_key: str | None = None
    openai_api_key: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def get_absolute_duckdb_path(self) -> Path:
        """Returns the absolute path to the DuckDB database file."""
        if self.duckdb_path.is_absolute():
            return self.duckdb_path
        return self.project_root / self.duckdb_path


# Global cached settings instance
settings = Settings()
