"""Smoke tests for the PromptCage FastAPI backend foundation."""

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import create_app


def _make_client(**overrides) -> TestClient:
    settings = Settings(
        app_name="PromptCage API Test",
        app_version="0.1.0-test",
        app_env="test",
        gemini_api_key=None,
        allowed_origins=["http://localhost:3000"],
        max_request_bytes=128,
        **overrides,
    )
    return TestClient(create_app(settings=settings))


def test_health_endpoint_returns_expected_metadata():
    client = _make_client()
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "PromptCage API Test"
    assert body["version"] == "0.1.0-test"
    assert body["environment"] == "test"
    assert body["llm_configured"] is False
    assert "timestamp" in body
    assert response.headers.get("X-Request-ID")


def test_health_preserves_incoming_request_id():
    client = _make_client()
    response = client.get("/health", headers={"X-Request-ID": "req-abc-123"})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == "req-abc-123"


def test_unknown_route_returns_structured_404():
    client = _make_client()
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "http_error"
    assert body["request_id"] == response.headers.get("X-Request-ID")


def test_oversized_request_body_is_rejected_with_413():
    client = _make_client()
    oversized = "x" * 256
    response = client.post(
        "/health",
        content=oversized,
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 413
    body = response.json()
    assert body["error"] == "payload_too_large"
    assert body["request_id"] == response.headers.get("X-Request-ID")


def test_oversized_chunked_body_without_content_length_is_rejected_with_413():
    client = _make_client()

    def chunk_gen():
        yield b"a" * 100
        yield b"b" * 100

    response = client.post(
        "/health",
        content=chunk_gen(),
        headers={"Content-Type": "application/octet-stream"},
    )

    assert response.status_code == 413
    body = response.json()
    assert body["error"] == "payload_too_large"
