"""
Application entry point for running with uvicorn.

Usage:
    uvicorn main:app --reload

Or run directly:
    python main.py
"""

from app.main import app    # noqa: F401 - Used by uvicorn

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)