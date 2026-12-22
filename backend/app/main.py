"""FastAPI entry point for oss-weekly-zh.

This is the backend skeleton: application factory, root endpoint and
health checks. Ranking, category and archive APIs are added in later
steps on top of the database schema; the static site under docs/ stays
live in the meantime.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel

from app import __version__
from app.config import Settings


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    timestamp: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application.

    A factory (instead of a module-level app only) lets tests create an
    isolated instance with their own settings.
    """
    settings = settings or Settings.from_env()

    app = FastAPI(
        title="oss-weekly-zh API",
        description=(
            "繁體中文開源精選週報後端 API：排行榜、分類、歷史期數。"
            "目前為骨架階段，先提供健康檢查。"
        ),
        version=__version__,
    )
    app.state.settings = settings

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    def health_payload() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=__version__,
            environment=settings.environment,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    # /health is the conventional probe path for hosts and uptime checks;
    # /api/v1/health keeps the same check available under the versioned API.
    app.get("/health", response_model=HealthResponse, tags=["meta"])(health_payload)
    app.get("/api/v1/health", response_model=HealthResponse, tags=["meta"])(
        health_payload
    )

    return app


app = create_app()
