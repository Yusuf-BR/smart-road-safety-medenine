"""Test isolation (D7): a write in one test never reaches another test.

Each pair of tests writes a row and then checks that the row is gone. The second
test of each pair asserts an absolute state (seed only, no marker), so it holds
whatever the order is, including a shuffled run.
"""

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Utilisateur
from app.seed.users_seed import DEMO_USERS

MARKER_EMAIL = "fuite@example.tn"
API_MARKER_EMAIL = "fuite-api@example.tn"
SEED_USER_COUNT = len(DEMO_USERS)


def test_the_test_works_inside_an_open_transaction(session):
    """The session is bound to a transaction that the fixture rolls back."""
    assert session.get_bind().in_transaction()


def test_a_committed_row_is_visible_during_the_test(session):
    session.add(
        Utilisateur(
            nom="Fuite",
            email=MARKER_EMAIL,
            mot_de_passe_hache="$2b$04$notarealhash",
            role="citoyen",
            actif=True,
        )
    )
    session.commit()
    assert session.scalar(
        select(func.count()).select_from(Utilisateur).where(Utilisateur.email == MARKER_EMAIL)
    ) == 1


def test_a_committed_row_from_another_test_is_gone(seeded):
    assert seeded.scalar(
        select(func.count()).select_from(Utilisateur).where(Utilisateur.email == MARKER_EMAIL)
    ) == 0
    assert seeded.scalar(select(func.count()).select_from(Utilisateur)) == SEED_USER_COUNT


def test_an_api_write_is_rolled_back(client_as):
    response = client_as("admin").post(
        "/users",
        json={
            "nom": "Fuite API",
            "email": API_MARKER_EMAIL,
            "password": "motdepasse123",
            "role": "citoyen",
        },
    )
    assert response.status_code == 201
    login = TestClient(app).post(
        "/auth/login", json={"email": API_MARKER_EMAIL, "password": "motdepasse123"}
    )
    assert login.status_code == 200


def test_an_api_write_from_another_test_is_gone(seeded):
    assert seeded.scalar(
        select(func.count()).select_from(Utilisateur).where(Utilisateur.email == API_MARKER_EMAIL)
    ) == 0
    assert seeded.scalar(select(func.count()).select_from(Utilisateur)) == SEED_USER_COUNT
