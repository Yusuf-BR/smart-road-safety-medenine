"""UT-07: admin-assisted password reset (no e-mail service in version 1)."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Historique


def test_admin_resets_a_password(seeded, session, client_as, make_user):
    target = make_user("citoyen", password="oldpassword123")
    admin = client_as("admin")
    admin_id = admin.get("/auth/me").json()["id"]

    response = admin.post(
        f"/users/{target.id}/reset-password",
        json={"new_password": "newpassword123"},
    )
    assert response.status_code == 200, response.text
    assert "mot_de_passe_hache" not in response.json()

    assert (
        TestClient(app)
        .post("/auth/login", json={"email": target.email, "password": "newpassword123"})
        .status_code
        == 200
    )
    assert (
        TestClient(app)
        .post("/auth/login", json={"email": target.email, "password": "oldpassword123"})
        .status_code
        == 401
    )

    session.expire_all()
    rows = session.scalars(
        select(Historique).where(
            Historique.entite == "utilisateur",
            Historique.identifiant == str(target.id),
        )
    ).all()
    assert any(row.nouvelle_valeur == "mot_de_passe réinitialisé" for row in rows)
    assert any(row.utilisateur_id == admin_id for row in rows)
    for row in rows:
        for value in (row.ancienne_valeur, row.nouvelle_valeur):
            assert value is None or "newpassword123" not in value


def test_reset_roles(seeded, make_user, client_as):
    target = make_user("citoyen")
    payload = {"new_password": "newpassword123"}

    assert (
        TestClient(app)
        .post(f"/users/{target.id}/reset-password", json=payload)
        .status_code
        == 401
    )
    assert (
        client_as("citoyen")
        .post(f"/users/{target.id}/reset-password", json=payload)
        .status_code
        == 403
    )
    assert (
        client_as("responsable")
        .post(f"/users/{target.id}/reset-password", json=payload)
        .status_code
        == 403
    )
    assert (
        client_as("admin")
        .post(f"/users/{target.id}/reset-password", json=payload)
        .status_code
        == 200
    )


def test_unknown_user_and_weak_password(seeded, client_as, make_user):
    admin = client_as("admin")
    assert (
        admin.post(
            "/users/999999/reset-password", json={"new_password": "newpassword123"}
        ).status_code
        == 404
    )
    target = make_user("citoyen")
    assert (
        admin.post(
            f"/users/{target.id}/reset-password", json={"new_password": "court"}
        ).status_code
        == 422
    )
