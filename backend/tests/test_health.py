"""Smoke tests for the backend skeleton endpoints."""

from fastapi.testclient import TestClient

from app import __version__
from app.config import Settings
from app.main import create_app

client = TestClient(create_app(Settings(environment="test")))


def test_root_points_to_docs_and_health() -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "oss-weekly-zh"
    assert body["version"] == __version__
    assert body["health"] == "/health"


def test_health_check() -> None:
    for path in ("/health", "/api/v1/health"):
        response = client.get(path)

        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["service"] == "oss-weekly-zh"
        assert body["version"] == __version__
        assert body["environment"] == "test"
        assert body["timestamp"]
