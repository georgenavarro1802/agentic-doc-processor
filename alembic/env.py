"""
Alembic environment configuration.

This file configures how Alembic connects to the database
and discovers models for auto-generating migrations.
"""

from logging.config import fileConfig

from sqlalchemy import pool, engine_from_config

from alembic import context

# Import our settings and models
from app.config import settings
from app.database import Base
from app.models import Document  # noqa: F401 - Import so Alembic discovers it

# Alembic Config object - access to alembic.ini values
config = context.config

# Set the database URL from our settings (overrides alembic.ini)
config.set_main_option("sqlalchemy.url", settings.database_url_sync)

# Setup logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# MetaData object for autogenerate support
# Alembic will compare this against the database to generate migrations
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    Generates SQL script without connecting to database.
    Useful for reviewing changes before applying.

    Usage: alembic upgrade head --sql
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode.

    Connects to database and applies migrations directly.
    This is the normal mode for development and production.

    Usage: alembic upgrade head
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # Don't use connection pooling for migrations
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


# Determine which mode to run
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
