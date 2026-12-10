"""Journal of the authentication events (UT-08, CR-09 traceability).

Every login success and failure writes a `historique` row. No password and no
token may appear in any stored value.
"""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Historique

PASSWORD = "demo-admin-2026"


def _journal_rows(session) -> list[Historique]:
    return list(session.scalars(select(Historique).where(Historique.entite == "auth")))


def test_login_success_writes_a_row(seeded, session):
    response = TestClient(app).post(
        "/auth/login", json={"email": "admin@demo.tn", "password": PASSWORD}
    )
    assert response.status_code == 200
    rows = _journal_rows(session)
    assert len(rows) == 1
    assert rows[0].identifiant == "admin@demo.tn"
    assert rows[0].nouvelle_valeur == "connexion réussie"
    assert rows[0].utilisateur_id is not None


def test_login_failure_writes_a_row(seeded, session):
    TestClient(app).post(
        "/auth/login", json={"email": "admin@demo.tn", "password": "mauvais-mot-de-passe"}
    )
    rows = _journal_rows(session)
    assert len(rows) == 1
    assert rows[0].nouvelle_valeur == "connexion refusée"
    assert rows[0].utilisateur_id is None


def test_unknown_email_failure_is_journalled(seeded, session):
    TestClient(app).post(
        "/auth/login", json={"email": "inconnu@demo.tn", "password": "motdepasse123"}
    )
    rows = _journal_rows(session)
    assert [row.identifiant for row in rows] == ["inconnu@demo.tn"]


def test_no_password_or_token_in_the_journal(seeded, session):
    client = TestClient(app)
    response = client.post("/auth/login", json={"email": "admin@demo.tn", "password": PASSWORD})
    token = response.json()["access_token"]
    client.post("/auth/login", json={"email": "admin@demo.tn", "password": PASSWORD + "x"})

    for row in session.scalars(select(Historique)):
        values = " ".join(
            value or ""
            for value in (row.ancienne_valeur, row.nouvelle_valeur, row.identifiant, row.entite)
        )
        assert PASSWORD not in values
        assert token not in values
        assert token.split(".")[2] not in values
