"""RBAC matrix: role × endpoint, 200/403, and 401 without a token (UT-04).

Only the endpoints of this task exist yet. Later tasks add rows here.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

ROLES = ("admin", "responsable", "citoyen")


def _user_body(email: str) -> dict:
    return {
        "nom": "Nouveau",
        "email": email,
        "password": "motdepasse123",
        "role": "citoyen",
    }


@pytest.mark.parametrize("method,path", [("GET", "/users"), ("POST", "/users")])
@pytest.mark.parametrize("role", ROLES)
def test_users_collection_matrix(seeded, auth_headers, method, path, role):
    client = TestClient(app)
    body = _user_body(f"{role}-{method.lower()}@example.tn") if method == "POST" else None
    response = client.request(method, path, json=body, headers=auth_headers(role))
    expected = (201 if method == "POST" else 200) if role == "admin" else 403
    assert response.status_code == expected, (role, method, path, response.text)


@pytest.mark.parametrize("role", ROLES)
def test_patch_user_matrix(seeded, make_user, auth_headers, role):
    target = make_user("citoyen")
    client = TestClient(app)
    response = client.patch(
        f"/users/{target.id}", json={"actif": False}, headers=auth_headers(role)
    )
    assert response.status_code == (200 if role == "admin" else 403)


@pytest.mark.parametrize("role", ROLES)
def test_me_allows_every_role(seeded, auth_headers, role):
    client = TestClient(app)
    response = client.get("/auth/me", headers=auth_headers(role))
    assert response.status_code == 200
    assert response.json()["role"] == role


@pytest.mark.parametrize(
    "method,path", [("GET", "/users"), ("POST", "/users"), ("GET", "/auth/me")]
)
def test_no_token_gives_401(seeded, method, path):
    response = TestClient(app).request(method, path)
    assert response.status_code == 401


def test_citoyen_and_responsable_cannot_reach_admin_area(seeded, client_as):
    assert client_as("citoyen").get("/users").status_code == 403
    assert client_as("responsable").get("/users").status_code == 403
