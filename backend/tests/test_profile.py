"""UT-06: self-service profile update (name and password)."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.main import app
from app.models import Historique

DEFAULT_PASSWORD = "motdepasse123"


def _client_for(user) -> TestClient:
    client = TestClient(app)
    client.headers.update(
        {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}
    )
    return client


def test_can_update_the_name(seeded, session, make_user):
    user = make_user("citoyen", password=DEFAULT_PASSWORD)
    client = _client_for(user)

    response = client.patch("/auth/me", json={"nom": "Nom Modifié"})
    assert response.status_code == 200, response.text
    assert response.json()["nom"] == "Nom Modifié"
    assert "mot_de_passe_hache" not in response.json()
    assert client.get("/auth/me").json()["nom"] == "Nom Modifié"

    session.expire_all()
    rows = session.scalars(
        select(Historique).where(
            Historique.entite == "utilisateur",
            Historique.identifiant == str(user.id),
        )
    ).all()
    assert any(row.nouvelle_valeur == "nom=Nom Modifié" for row in rows)


def test_can_change_the_password_with_the_current_one(seeded, session, make_user):
    user = make_user("citoyen", password=DEFAULT_PASSWORD)
    client = _client_for(user)

    response = client.patch(
        "/auth/me",
        json={
            "current_password": DEFAULT_PASSWORD,
            "new_password": "nouveaupass123",
        },
    )
    assert response.status_code == 200, response.text

    assert (
        TestClient(app)
        .post("/auth/login", json={"email": user.email, "password": "nouveaupass123"})
        .status_code
        == 200
    )
    assert (
        TestClient(app)
        .post("/auth/login", json={"email": user.email, "password": DEFAULT_PASSWORD})
        .status_code
        == 401
    )


def test_wrong_current_password_is_rejected(seeded, session, make_user):
    user = make_user("citoyen", password=DEFAULT_PASSWORD)
    client = _client_for(user)

    response = client.patch(
        "/auth/me",
        json={"current_password": "incorrect", "new_password": "nouveaupass123"},
    )
    assert response.status_code == 422
    # The password did not change.
    assert (
        TestClient(app)
        .post("/auth/login", json={"email": user.email, "password": DEFAULT_PASSWORD})
        .status_code
        == 200
    )


def test_weak_and_forbidden_inputs_are_rejected(seeded, session, make_user):
    user = make_user("citoyen", password=DEFAULT_PASSWORD)
    client = _client_for(user)

    assert (
        client.patch(
            "/auth/me",
            json={"current_password": DEFAULT_PASSWORD, "new_password": "court"},
        ).status_code
        == 422
    )
    # Role and extra fields cannot be escalated through the profile.
    assert client.patch("/auth/me", json={"role": "admin"}).status_code == 422
    assert client.get("/auth/me").json()["role"] == "citoyen"


def test_requires_a_token(seeded):
    assert (
        TestClient(app).patch("/auth/me", json={"nom": "Sans Jeton"}).status_code
        == 401
    )


def test_the_password_is_never_journalled(seeded, session, make_user):
    user = make_user("citoyen", password=DEFAULT_PASSWORD)
    client = _client_for(user)
    assert (
        client.patch(
            "/auth/me",
            json={
                "current_password": DEFAULT_PASSWORD,
                "new_password": "secretpass123",
            },
        ).status_code
        == 200
    )

    session.expire_all()
    rows = session.scalars(
        select(Historique).where(
            Historique.entite == "utilisateur",
            Historique.identifiant == str(user.id),
        )
    ).all()
    assert any(row.nouvelle_valeur == "mot_de_passe=modifié" for row in rows)
    for row in rows:
        for value in (row.ancienne_valeur, row.nouvelle_valeur):
            assert value is None or "secretpass123" not in value
