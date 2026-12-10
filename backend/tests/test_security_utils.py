"""Security utilities: bcrypt hashing and JWT (UT-01)."""

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    TokenError,
    create_access_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_the_password_and_verifies():
    hashed = hash_password("motdepasse123")
    assert hashed != "motdepasse123"
    assert hashed.startswith("$2")
    assert verify_password("motdepasse123", hashed)


def test_wrong_password_is_rejected():
    hashed = hash_password("motdepasse123")
    assert not verify_password("autre-mot-de-passe", hashed)


def test_unknown_hash_format_is_rejected():
    assert not verify_password("motdepasse123", "pas-un-hash")


def test_token_roundtrip_has_the_documented_claims():
    token = create_access_token(42, "responsable")
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "responsable"
    assert "exp" in payload
    assert set(payload) == {"sub", "role", "exp", "iat"}


def test_expired_token_is_rejected():
    token = create_access_token(1, "admin", expires_minutes=-1)
    with pytest.raises(TokenError):
        decode_token(token)


def test_tampered_token_is_rejected():
    token = create_access_token(1, "citoyen")
    header, payload, signature = token.split(".")
    tampered = ".".join([header, payload, signature[:-2] + "AA"])
    with pytest.raises(TokenError):
        decode_token(tampered)


def test_token_signed_with_another_secret_is_rejected():
    token = jwt.encode(
        {"sub": "1", "role": "admin"}, "another-secret", algorithm=settings.jwt_algorithm
    )
    with pytest.raises(TokenError):
        decode_token(token)
