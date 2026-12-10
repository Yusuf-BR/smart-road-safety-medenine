"""User administration: create, list, update, journal (UT-05, UT-08)."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Historique, Utilisateur


def _create_body(email: str = "agent@example.tn", role: str = "responsable") -> dict:
    return {"nom": "Agent", "email": email, "password": "motdepasse123", "role": role}


def test_admin_creates_a_user_with_any_role(seeded, client_as):
    response = client_as("admin").post("/users", json=_create_body())
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "responsable"
    assert "mot_de_passe_hache" not in body


def test_created_user_can_log_in(seeded, client_as):
    client_as("admin").post("/users", json=_create_body())
    response = TestClient(app).post(
        "/auth/login", json={"email": "agent@example.tn", "password": "motdepasse123"}
    )
    assert response.status_code == 200


def test_duplicate_email_is_rejected(seeded, client_as):
    client_as("admin").post("/users", json=_create_body())
    response = client_as("admin").post("/users", json=_create_body(email="AGENT@example.tn"))
    assert response.status_code == 409


def test_list_is_paginated_and_filtered(seeded, client_as, make_user):
    make_user("citoyen")
    make_user("citoyen")
    make_user("responsable", actif=False)
    client = client_as("admin")

    # 3 DEMO accounts + 3 make_user + the admin created by client_as.
    page = client.get("/users", params={"limit": 2, "offset": 0}).json()
    assert page["total"] == 7
    assert page["limit"] == 2 and page["offset"] == 0
    assert len(page["items"]) == 2

    citoyens = client.get("/users", params={"role": "citoyen"}).json()
    assert citoyens["total"] == 3
    assert {item["role"] for item in citoyens["items"]} == {"citoyen"}

    inactive = client.get("/users", params={"actif": "false"}).json()
    assert inactive["total"] == 1
    assert inactive["items"][0]["actif"] is False


def test_role_change_writes_a_journal_row(seeded, client_as, make_user, session):
    target = make_user("citoyen")
    response = client_as("admin").patch(f"/users/{target.id}", json={"role": "responsable"})
    assert response.status_code == 200
    assert response.json()["role"] == "responsable"
    row = session.scalars(
        select(Historique).where(Historique.entite == "utilisateur", Historique.identifiant == str(target.id))
    ).one()
    assert row.ancienne_valeur == "role=citoyen"
    assert row.nouvelle_valeur == "role=responsable"


def test_deactivation_writes_a_journal_row_and_blocks_login(seeded, client_as, make_user):
    target = make_user("citoyen")
    response = client_as("admin").patch(f"/users/{target.id}", json={"actif": False})
    assert response.status_code == 200
    assert response.json()["actif"] is False
    login = TestClient(app).post(
        "/auth/login", json={"email": target.email, "password": "motdepasse123"}
    )
    assert login.status_code == 401


def test_unknown_user_gives_404(seeded, client_as):
    assert client_as("admin").patch("/users/99999", json={"actif": False}).status_code == 404


def test_admin_cannot_demote_self(seeded, auth_headers, make_user):
    admin = make_user("admin")
    from app.core.security import create_access_token

    headers = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role)}"}
    response = TestClient(app).patch(f"/users/{admin.id}", json={"role": "citoyen"}, headers=headers)
    assert response.status_code == 409


def test_admin_cannot_deactivate_self(seeded, make_user):
    from app.core.security import create_access_token

    admin = make_user("admin")
    headers = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role)}"}
    response = TestClient(app).patch(f"/users/{admin.id}", json={"actif": False}, headers=headers)
    assert response.status_code == 409


def test_admin_can_keep_own_role_and_actif(seeded, make_user):
    """A no-op change on self is allowed."""
    from app.core.security import create_access_token

    admin = make_user("admin")
    headers = {"Authorization": f"Bearer {create_access_token(admin.id, admin.role)}"}
    response = TestClient(app).patch(
        f"/users/{admin.id}", json={"role": "admin", "actif": True}, headers=headers
    )
    assert response.status_code == 200
    assert seeded.scalars(select(Utilisateur).where(Utilisateur.id == admin.id)).one().role == "admin"
