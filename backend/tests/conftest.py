"""Pytest fixtures.

Tests always run against a separate database (`TEST_DATABASE_URL`), never the
application database. `DATABASE_URL` is set before the app engine is imported so
`app.core.db.engine` points at the test database too.

Isolation (decision D7): the schema is created and the seed is applied ONCE per
session, then every test runs inside one transaction that is rolled back at the
end. The API and the test fixtures share that transaction's connection, so a row
written by a test (or by an endpoint it calls) never reaches another test.

Security settings are also set before any app import: the code has no default
secret. The shared helpers `make_user`, `auth_headers` and `client_as` are
documented in `docs/testing.md`.
"""

import os
import tempfile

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
# Report photos go to a temporary directory: tests never write into the repo.
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="srs-uploads-")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Connection  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

import app.models  # noqa: E402,F401  (registers every table on Base.metadata)
from app.core.db import Base, SessionLocal, engine, get_session  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Utilisateur  # noqa: E402
from app.seed.run import run_seed  # noqa: E402

DEFAULT_PASSWORD = "motdepasse123"


def _session_on(connection: Connection) -> Session:
    """Session bound to the test transaction.

    `create_savepoint` turns every `commit()` into a savepoint release, so the
    outer transaction stays open and can be rolled back after the test (D7).
    """
    factory = sessionmaker(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    return factory()


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    """Create the PostGIS schema and apply the seed once per session (D7)."""
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        run_seed(session)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def db_connection(seeded_database) -> Iterator[Connection]:
    """One transaction per test, rolled back at the end.

    The API dependency `get_session` is overridden to use the same connection,
    so endpoint writes belong to the test transaction and disappear with it.
    """
    connection = engine.connect()
    transaction = connection.begin()

    def _get_test_session() -> Iterator[Session]:
        with _session_on(connection) as session:
            yield session

    app.dependency_overrides[get_session] = _get_test_session
    yield connection
    app.dependency_overrides.pop(get_session, None)
    transaction.rollback()
    connection.close()


@pytest.fixture()
def session(db_connection) -> Iterator[Session]:
    """ORM session bound to the rolled-back test transaction."""
    session = _session_on(db_connection)
    yield session
    session.close()


@pytest.fixture()
def seeded(session):
    """Session with the full seed applied.

    The seed is applied once per session (D7); this fixture now only hands over
    the session, and test writes are rolled back after the test.
    """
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
