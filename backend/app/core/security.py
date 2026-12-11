"""Password hashing, JWT access tokens and the role guard (UT-01..UT-04).

Passwords are hashed with bcrypt directly (no passlib). Tokens are HS256 JWTs
whose payload is exactly `sub` (user id), `role` and `exp`.

`require_role(*roles)` is the only way a route is protected. The returned
dependency carries `_required_roles`, so `tests/test_route_protection.py` can
discover it and fail when a route is left unprotected (CR-11, UT-04).
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_session
from app.models import Utilisateur

TOKEN_TYPE = "bearer"


class TokenError(Exception):
    """The token is not a valid access token for this application."""


def hash_password(password: str) -> str:
    """Hash a password with bcrypt at the configured work factor (D6)."""
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    """Check a password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        # Stored value is not a bcrypt hash.
        return False


def create_access_token(
    subject: int | str,
    role: str,
    expires_minutes: int | None = None,
    now: datetime | None = None,
) -> str:
    """Build a signed access token.

    `expires_minutes` is relative to `now` (default: the current time), which
    lets tests create an already expired token with a negative value.
    """
    issued_at = now or datetime.now(timezone.utc)
    lifetime = settings.access_token_expire_minutes if expires_minutes is None else expires_minutes
    payload = {
        "sub": str(subject),
        "role": role,
        "exp": issued_at + timedelta(minutes=lifetime),
        "iat": issued_at,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    """Decode and verify a token. Raises `TokenError` when it is not usable."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except jwt.InvalidTokenError as error:
        raise TokenError("jeton invalide ou expiré") from error
    if "sub" not in payload or "role" not in payload:
        raise TokenError("jeton incomplet")
    return payload


bearer_scheme = HTTPBearer(auto_error=False, description="Jeton JWT obtenu via /auth/login")

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Authentification requise",
    headers={"WWW-Authenticate": TOKEN_TYPE.capitalize()},
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> Utilisateur:
    """Load the user of the Bearer token.

    Rejects a missing, invalid or expired token, and an unknown or inactive
    account.
    """
    if credentials is None:
        raise CREDENTIALS_EXCEPTION
    try:
        payload = decode_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (TokenError, ValueError):
        raise CREDENTIALS_EXCEPTION from None
    user = session.get(Utilisateur, user_id)
    if user is None or not user.actif:
        raise CREDENTIALS_EXCEPTION
    return user


def require_role(*roles: str):
    """Dependency factory: the current user must have one of `roles`.

    The returned function is marked with `_required_roles` so tests can check
    that every API route declares its minimum role.
    """

    def dependency(current_user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès refusé pour ce rôle",
            )
        return current_user

    dependency._required_roles = tuple(roles)  # type: ignore[attr-defined]
    return dependency
