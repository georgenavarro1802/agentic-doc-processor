"""
Application configuration using Pydantic Settings

Loads configuration from environment variables and .env file
All settings are typed-validated and have sensible defaults for development.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Pydantic Settings automatically:
    - Reads from .env file if present
    - Validates types
    - Provides defaults
    - Converts UPPER_CASE env vars to lower_case attributes
    """

    # Application
    app_name: str = "Agentic Document Processor"
    debug: bool = True

    # Database
    db_host: str = "localhost"
    db_port: int = 5432
    db_user: str = "agentic"
    db_password: str = "agentic123"
    db_name: str = "agentic_docs"

    # LLM Configuration
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    default_llm_provider: str = "gtp-4o-mini"   # Default model for LiteLLM

    @property
    def database_url(self) -> str:
        """
        Constructs async PostgreSQL connection URL.

        Format: postgresql+asyncpg://user:password@host:port/dbname
        - postgresql+asyncpg: SQLAlchemy dialect for async PostgreSQL
        - asyncpg: The async driver we're using
        :return:
        """
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def database_url_sync(self) -> str:
        """
        Sync database URL for Alembic migrations.

        Alembic doesn't support async, so we need a sync URL.
        Uses psycopg (v3) as the sync driver.
        :return:
        """
        return f"postgresql+psycopg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    model_config = SettingsConfigDict(
        env_file=".env",            # Load from .env file
        env_file_encoding="utf-8",  # File encoding
        case_sensitive=False,       # DB_HOST = db_host
        extra="ignore"              # Ignore extra env vars
    )

# Singleton instance - Import this throughout the app
settings = Settings()

