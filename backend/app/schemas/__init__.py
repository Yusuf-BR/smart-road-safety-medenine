"""Pydantic schemas for the API."""

from pydantic import BaseModel

from app.schemas.auth import (
    LoginIn,
    PasswordResetIn,
    ProfileUpdateIn,
    RegisterIn,
    TokenResponse,
    UserCreateIn,
    UserPage,
    UserPublic,
    UserUpdateIn,
)


class HealthResponse(BaseModel):
    """Response of GET /health."""

    status: str
    database: str
    app: str
    version: str


__all__ = [
    "HealthResponse",
    "LoginIn",
    "PasswordResetIn",
    "ProfileUpdateIn",
    "RegisterIn",
    "TokenResponse",
    "UserCreateIn",
    "UserPage",
    "UserPublic",
    "UserUpdateIn",
]
