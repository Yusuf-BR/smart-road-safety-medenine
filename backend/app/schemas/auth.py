"""Schemas of the authentication and user endpoints.

No schema exposes `mot_de_passe_hache` (UT-01, UT-02).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["admin", "responsable", "citoyen"]


class UserPublic(BaseModel):
    """A user as returned by the API. Never contains password data."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nom: str
    email: str
    role: Role
    actif: bool
    date_creation: datetime


class RegisterIn(BaseModel):
    """Public registration: always creates a `citoyen`.

    `role` is not part of the schema and extra fields are rejected, so a
    request cannot escalate its role.
    """

    model_config = ConfigDict(extra="forbid")

    nom: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    """Login body."""

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Answer of POST /auth/login."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserCreateIn(BaseModel):
    """Admin account creation: any role."""

    nom: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Role = "citoyen"


class UserUpdateIn(BaseModel):
    """Admin update: role and/or active flag."""

    role: Role | None = None
    actif: bool | None = None


class ProfileUpdateIn(BaseModel):
    """Self-service profile update (UT-06). A password change needs the current one."""

    model_config = ConfigDict(extra="forbid")

    nom: str | None = Field(default=None, min_length=2, max_length=120)
    current_password: str | None = Field(default=None, max_length=128)
    new_password: str | None = Field(default=None, min_length=8, max_length=128)


class PasswordResetIn(BaseModel):
    """Admin-assisted password reset (UT-07, no e-mail service)."""

    model_config = ConfigDict(extra="forbid")

    new_password: str = Field(min_length=8, max_length=128)


class UserPage(BaseModel):
    """Paginated user list."""

    items: list[UserPublic]
    total: int
    limit: int
    offset: int
