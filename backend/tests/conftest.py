"""Pytest fixtures.

Tests always run against a separate database (`TEST_DATABASE_URL`), never the
application database. `DATABASE_URL` is set before the app engine is imported so
`app.core.db.engine` points at the test database too.
"""

import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402,F401  (registers every table on Base.metadata)
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.seed.run import run_seed  # noqa: E402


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
