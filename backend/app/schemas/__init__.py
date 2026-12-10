"""Pydantic schemas for the API."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response of GET /health."""

    status: str
    database: str
    app: str
    version: str
