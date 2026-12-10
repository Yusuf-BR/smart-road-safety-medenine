"""POST /auth/login and GET /auth/me (UT-03)."""

from fastapi.testclient import TestClient

from app.core.security import decode_token
from app.main import app


def test_login_success_returns_a_token(seeded):
    response = TestClient(app).post(
        "/auth/login", json={"email": "admin@demo.tn", "password": "demo-admin-2026"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    payload = decode_token(body["access_token"])
    assert payload["role"] == "admin"
    assert payload["sub"].isdigit()


def test_login_email_is_case_insensitive(seeded):
    response = TestClient(app).post(
        "/auth/login", json={"email": "ADMIN@DEMO.TN", "password": "demo-admin-2026"}
    )
    assert response.status_code == 200


def test_wrong_password_and_unknown_email_give_the_same_error(seeded):
    client = TestClient(app)
    wrong_password = client.post(
        "/auth/login", json={"email": "admin@demo.tn", "password": "mauvais-mot-de-passe"}
    )
    unknown_email = client.post(
        "/auth/login", json={"email": "inconnu@demo.tn", "password": "mauvais-mot-de-passe"}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_inactive_user_cannot_log_in(seeded, make_user):
    user = make_user("citoyen", actif=False, password="motdepasse123")
    response = TestClient(app).post(
        "/auth/login", json={"email": user.email, "password": "motdepasse123"}
    )
    assert response.status_code == 401


def test_me_returns_the_current_user(seeded):
    client = TestClient(app)
    login = client.post(
        "/auth/login", json={"email": "responsable@demo.tn", "password": "demo-responsable-2026"}
    )
    token = login.json()["access_token"]
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "responsable@demo.tn"
    assert body["role"] == "responsable"
    assert "mot_de_passe_hache" not in body


def test_me_without_token_is_unauthorized(seeded):
    assert TestClient(app).get("/auth/me").status_code == 401
