"""
FastAPI application entry point.

This module:
- Creates the FastAPI application instance
- Configures middleware and exception handlers
- Registers application routes
- Provides health check endpoint
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine
from app.routers import documents_router, processing_router

# -----------------------------------------------------------------------------
# Lifespan Events
# -----------------------------------------------------------------------------
# Handles startup and shutdown events for the application

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events.

    Startup:
        - Log that the application is starting up
        - Could initialize connections, caches, etc.

    Shutdown:
        - Dispose database engine (close all connections)
        - Cloud cleanup resources, flush caches, etc.
    """
    # Startup
    print(f" Starting {settings.app_name}...")
    print(f" Database {settings.db_host}:{settings.db_port}/{settings.db_name}")
    print(f" Default LLM: {settings.default_llm_provider}")

    yield # Application runs here

    # Shutdown
    print(f" Shutting down {settings.app_name}...")
    await engine.dispose()


# -----------------------------------------------------------------------------
# Create Application
# -----------------------------------------------------------------------------

app = FastAPI(
    title=settings.app_name,
    description="""A production-ready document processing pipeline powered by:
- **LangGraph** for agentic workflows
- **LiteLLM** for multi-provider LLM support
- **FastAPI** for high-performance async API

**Features**
- Upload documents for processing 
- Automatic document classification 
- Structured data extraction using LLMs
- Human-in-the-loop approval workflows 
""",
    version="0.1.0",
    lifespan=lifespan,
)

# -----------------------------------------------------------------------------
# Middleware
# -----------------------------------------------------------------------------
# CORS: Allow cross-origin requests (needed for frontend apps)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------------------------------------------------
# Routers
# -----------------------------------------------------------------------------
# Register all API routers

app.include_router(documents_router)
app.include_router(processing_router)


# -----------------------------------------------------------------------------
# Health Check
# -----------------------------------------------------------------------------

@app.get("/", tags=["Health"])
async def root():
    """
    Root endpoint - basic health check.

    Returns:
        Application name and status
    """
    return {
        "app": settings.app_name,
        "status": "healthy",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Detailed health check endpoint.

    Useful for load balancers and monitoring systems.

    Returns:
        Health status with configuration info
    """
    return {
        "status": "healthy",
        "database": f"{settings.db_host}:{settings.db_port}",
        "llm_provider": settings.default_llm_provider,
        "debug": settings.debug,
    }
