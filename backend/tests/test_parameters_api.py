"""CR-07: parameters are versioned through the API, weights stay consistent."""

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Historique, Parametre


def test_roles_on_parameters(seeded, client_as):
    assert TestClient(app).get("/parameters").status_code == 401
    assert client_as("responsable").get("/parameters").status_code == 403
    assert client_as("citoyen").get("/parameters").status_code == 403
    assert client_as("admin").get("/parameters").status_code == 200

    patch = {"valeur": "95"}
    assert TestClient(app).patch("/parameters/v_haut", json=patch).status_code == 401
    assert client_as("responsable").patch("/parameters/v_haut", json=patch).status_code == 403
    assert client_as("citoyen").patch("/parameters/v_haut", json=patch).status_code == 403


def test_list_returns_current_versions(seeded, client_as):
    body = client_as("admin").get("/parameters").json()
    by_key = {item["cle"]: item for item in body["items"]}
    assert by_key["v_bas"]["valeur"] == "30"
    assert by_key["v_bas"]["version"] == 1
    assert by_key["poids_vitesse"]["valeur"] == "25"


def test_patch_creates_a_new_version_and_a_history_row(seeded, client_as, session):
    response = client_as("admin").patch("/parameters/v_haut", json={"valeur": 95})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["version"] == 2
    assert body["valeur"] == "95"
    assert body["recompute_required"] is True

    versions = session.scalar(
        select(func.count()).select_from(Parametre).where(Parametre.cle == "v_haut")
    )
    assert versions == 2
    history = session.scalars(
        select(Historique).where(Historique.entite == "parametre")
    ).all()
    assert len(history) == 1
    assert history[0].ancienne_valeur == "110"
    assert history[0].nouvelle_valeur == "95"


def test_unknown_parameter_is_404(seeded, client_as):
    response = client_as("admin").patch("/parameters/inconnu", json={"valeur": "1"})
    assert response.status_code == 404


def test_weights_must_still_sum_to_100(seeded, client_as):
    response = client_as("admin").patch("/parameters/poids_vitesse", json={"valeur": 35})
    assert response.status_code == 422
    assert "100" in response.json()["detail"]


def test_non_score_parameter_does_not_need_a_recompute(seeded, client_as):
    response = client_as("admin").patch(
        "/parameters/taux_actualisation_pct", json={"valeur": 10}
    )
    assert response.status_code == 200
    assert response.json()["recompute_required"] is False


def test_after_a_patch_and_recompute_the_score_changes(seeded, client_as):
    client = client_as("admin")
    client.post("/risk/recompute")
    before = {
        item["segment_id"]: item["score"]
        for item in client.get("/risk/segments", params={"limit": 100}).json()["items"]
    }

    assert client.patch("/parameters/v_haut", json={"valeur": 60}).status_code == 200
    assert client.post("/risk/recompute").status_code == 200
    after = {
        item["segment_id"]: item["score"]
        for item in client.get("/risk/segments", params={"limit": 100}).json()["items"]
    }
    assert any(before[segment_id] != after[segment_id] for segment_id in before)
