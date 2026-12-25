"""Common API schemas for health checks and structured errors."""

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response payload for the service health-check endpoint."""

    status: str = Field(description="Overall service status: ok or degraded.")
    app_name: str
    environment: str
    mock_mode: bool
    database: str = Field(description="Database connectivity status: connected or error.")


class ErrorResponse(BaseModel):
    """Standardized JSON error response returned by centralized handlers."""

    error: str = Field(description="Machine-readable error code.")
    message: str = Field(description="Human-readable error description.")
    details: Any | None = Field(default=None, description="Optional validation details.")
