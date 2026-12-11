"""Pytest fixtures.

Tests always run against a separate database (`TEST_DATABASE_URL`), never the
application database. `DATABASE_URL` is set before the app engine is imported so
`app.core.db.engine` points at the test database too.

Security settings are also set before any app import: the code has no default
secret. The shared helpers `make_user`, `auth_headers` and `client_as` are
documented in `docs/testing.md`.
"""

import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET", "test-only-secret-not-used-anywhere-else")
os.environ.setdefault("DEMO_ADMIN_PASSWORD", "demo-admin-2026")
os.environ.setdefault("DEMO_RESPONSABLE_PASSWORD", "demo-responsable-2026")
os.environ.setdefault("DEMO_CITOYEN_PASSWORD", "demo-citoyen-2026")
# Low bcrypt work factor: the suite hashes hundreds of passwords (D6).
os.environ["BCRYPT_ROUNDS"] = "4"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402,F401  (registers every table on Base.metadata)
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Utilisateur  # noqa: E402
from app.seed.run import run_seed  # noqa: E402

DEFAULT_PASSWORD = "motdepasse123"


@pytest.fixture(scope="session", autouse=True)
def database_schema():
    """Create the PostGIS schema once per test session, drop it at the end."""
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_database(database_schema):
    """Start every test with empty tables."""
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture()
def session():
    """ORM session bound to the test database."""
    with SessionLocal() as db:
        yield db


@pytest.fixture()
def seeded(session):
    """Session with the full seed applied."""
    run_seed(session)
    return session


@pytest.fixture()
def make_user(session):
    """Create a user in the test database.

    Usage: `user = make_user("admin")` or `make_user("citoyen", actif=False)`.
    """

    counter = {"value": 0}

    def _make(role: str = "citoyen", actif: bool = True, password: str = DEFAULT_PASSWORD):
        counter["value"] += 1
        user = Utilisateur(
            nom=f"Utilisateur {counter['value']}",
            email=f"user{counter['value']}@example.tn",
            mot_de_passe_hache=hash_password(password),
            role=role,
            actif=actif,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user

    return _make


@pytest.fixture()
def auth_headers(make_user):
    """Ready-to-use Bearer headers for a given role."""

    def _headers(role: str = "citoyen", actif: bool = True) -> dict[str, str]:
        user = make_user(role, actif=actif)
        token = create_access_token(user.id, user.role)
        return {"Authorization": f"Bearer {token}"}

    return _headers


@pytest.fixture()
def client_as(auth_headers):
    """TestClient already authenticated with a given role."""

    def _client(role: str = "citoyen") -> TestClient:
        client = TestClient(app)
        client.headers.update(auth_headers(role))
        return client

    return _client
