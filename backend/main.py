"""Root ASGI entrypoint for Vercel Python / Uvicorn deployment."""

from app.main import app

__all__ = ["app"]
