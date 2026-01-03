"""
API routers package.

Import all routers here for easy access.
"""

from app.routers.documents import router as documents_router
from app.routers.processing import router as processing_router

__all__ = ["documents_router", "processing_router"]