"""bcrypt work factor: strong in production, low in tests (D6).

The suite hashes hundreds of passwords, so `conftest.py` sets `BCRYPT_ROUNDS=4`.
These tests keep that shortcut honest: the default read by a deployment that
sets nothing must stay at least 12, and only the test environment may go lower.
"""

from app.core.config import Settings, settings
from app.core.security import hash_password, verify_password

PRODUCTION_DEFAULT = Settings.model_fields["bcrypt_rounds"].default


def test_production_default_cost_is_at_least_twelve():
    assert PRODUCTION_DEFAULT >= 12


def test_test_environment_uses_a_lower_cost():
    assert settings.bcrypt_rounds == 4
    assert settings.bcrypt_rounds < PRODUCTION_DEFAULT


def test_hash_uses_the_configured_cost_and_still_verifies():
    hashed = hash_password("motdepasse123")
    cost = int(hashed.split("$")[2])
    assert cost == settings.bcrypt_rounds
    assert verify_password("motdepasse123", hashed)
