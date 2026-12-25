"""Tests for application startup, health endpoint, CORS, and error handling."""

from fastapi import status
from fastapi.testclient import TestClient


def test_health_endpoint_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "Sakhie Backend"
    assert data["environment"] == "test"
    assert data["mock_mode"] is True
    assert data["database"] == "connected"


def test_cors_allows_configured_origin(client: TestClient) -> None:
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == status.HTTP_200_OK
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_validation_error_uses_centralized_handler(client: TestClient) -> None:
    response = client.post(
        "/api/v1/voice/turn",
        json={"transcript": "", "language_code": "invalid-lang"},
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    data = response.json()
    assert data["error"] == "validation_error"
    assert data["message"] == "Request validation failed."
    assert isinstance(data["details"], list)
