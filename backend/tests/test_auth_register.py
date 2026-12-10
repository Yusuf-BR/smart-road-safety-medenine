"""POST /auth/register: citoyen only, no password data in the answer (UT-02)."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Utilisateur

BODY = {"nom": "Amine", "email": "Amine@Example.TN", "password": "motdepasse123"}


def test_register_creates_a_citoyen(seeded):
    response = TestClient(app).post("/auth/register", json=BODY)
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "citoyen"
    assert body["email"] == "amine@example.tn"  # stored lowercased
    assert body["actif"] is True
    assert "mot_de_passe_hache" not in body
    assert "password" not in body


def test_registered_user_is_stored_with_a_hash(seeded):
    TestClient(app).post("/auth/register", json=BODY)
    user = seeded.scalars(
        select(Utilisateur).where(Utilisateur.email == "amine@example.tn")
    ).one()
    assert user.mot_de_passe_hache != BODY["password"]
    assert user.mot_de_passe_hache.startswith("$2")


def test_duplicate_email_is_case_insensitive(seeded):
    client = TestClient(app)
    assert client.post("/auth/register", json=BODY).status_code == 201
    duplicate = dict(BODY, email="AMINE@example.tn")
    assert client.post("/auth/register", json=duplicate).status_code == 409


def test_weak_password_is_rejected(seeded):
    response = TestClient(app).post("/auth/register", json=dict(BODY, password="court"))
    assert response.status_code == 422


def test_invalid_email_is_rejected(seeded):
    response = TestClient(app).post("/auth/register", json=dict(BODY, email="pas-un-email"))
    assert response.status_code == 422


def test_role_in_body_cannot_create_an_admin(seeded):
    client = TestClient(app)
    response = client.post("/auth/register", json=dict(BODY, role="admin"))
    # The schema rejects the extra field.
    assert response.status_code == 422
    created_as_citoyen = client.post(
        "/auth/register", json=dict(BODY, email="autre@example.tn")
    )
    assert created_as_citoyen.json()["role"] == "citoyen"


def test_new_citoyen_can_log_in(seeded):
    client = TestClient(app)
    client.post("/auth/register", json=BODY)
    login = client.post(
        "/auth/login", json={"email": "amine@example.tn", "password": BODY["password"]}
    )
    assert login.status_code == 200
