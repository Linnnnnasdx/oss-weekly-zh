"""FastAPI entry point for oss-weekly-zh.

Current stage: application factory, health checks, and the SQLite
schema (categories / issues / projects) initialised on startup.
Ranking, category and archive APIs are added in later steps on top of
that schema; the static site under docs/ stays live in the meantime.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel

from app import __version__
from app.config import Settings
from app.db import connect, init_db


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

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Create tables and seed categories if needed. init_db is
        # idempotent, so running it on every startup is safe and keeps
        # a fresh deployment from needing a separate migration step yet.
        conn = connect(settings.database_url)
        try:
            init_db(conn)
        finally:
            conn.close()
        yield

    app = FastAPI(
        title="oss-weekly-zh API",
        description=(
            "繁體中文開源精選週報後端 API：排行榜、分類、歷史期數。"
            "目前為骨架與資料庫 schema 階段，先提供健康檢查。"
        ),
        version=__version__,
        lifespan=lifespan,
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
