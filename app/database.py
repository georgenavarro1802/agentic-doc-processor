"""
Database connection and session management using SQLAlchemy 2.0 async.

This module provides:
- Async engine: Manages connection pool to PostgreSQL
- Async session factory: Creates database sessions for queries
- Base class: Parent class for all SQLAlchemy models
- Dependency: FastAPI dependency for injecting sessions into endpoints
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

# ----------------------------------------------------------------------------------
# Async Engine
# ----------------------------------------------------------------------------------
# The engine manages the connection pool to PostgreSQL
# - pool_pre_ping: Tests connections before using them (handles dropped connections)
# - echo: Logs all SQL queries (useful for debugging, disable in production)

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,             # Verify connection is alive before using
    echo=True                       # Log SQL queries with debug=True
)

# ----------------------------------------------------------------------------------
# Async Session Factory
# ----------------------------------------------------------------------------------
# Creates session instances for database operations
# - expire_on_commit = False: Objects remain accesible after commit
# (important for returning data from endpoints after committing)

async_session_maker = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,     # Keep objects usable after commit
    autoflush=False             # Don't auto-flush before queries (explicit control)
)

# ----------------------------------------------------------------------------------
# Base Model Class
# ----------------------------------------------------------------------------------
# All SQLAlchemy models inherit from this class
# Using DeclarativeBase (SQLAlchemy 2.0 style) instead of declarative_base (SQLAlchemy 1.4 style)

class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy models.

    Example:
        class Document(Base):
            __tablename__ = 'documents'
            id: Mapped[int] = mapped_column(primary_key=True)
    """
    pass


# ----------------------------------------------------------------------------------
# FastAPI Dependency
# ----------------------------------------------------------------------------------
# Use this in endpoints to get a database session for querying
# The session is automatically closed after the request is complete

async def get_db() -> AsyncSession:
    """
    FastAPI dependency that provides a database session for querying.

    Usage:
        @app.get("/documents')
        async def list_documents(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Document))
            return result.scalars().all()

    Yields:
        AsyncSession: Database session for the request
    :return:
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()  # Commit if no errors
        except Exception:
            await session.rollback()
            raise


### The flow of a request looks like this: ### 
# Request arrives
#    ↓
# FastAPI calls get_db()
#    ↓
# An AsyncSession is created from the pool.
#    ↓
# Your endpoint uses the session.
#    ↓
# If OK → automatic commit
# If error → automatic rollback
#     ↓
# Session is closed and returned to the pool.