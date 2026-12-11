"""GET /segments/{id}: stars, attributes, DEMO flag and score visibility (Prompt 05)."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Segment
from app.models.enums import PERIODES, USAGERS


def _first_segment_id(session) -> int:
    return session.scalar(select(Segment.id).order_by(Segment.id))


def test_requires_a_token(seeded, session):
    segment_id = _first_segment_id(session)
    assert TestClient(app).get(f"/segments/{segment_id}").status_code == 401


def test_citoyen_gets_the_sheet_without_the_score_number(seeded, session, client_as):
    segment_id = _first_segment_id(session)
    response = client_as("citoyen").get(f"/segments/{segment_id}")
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["id"] == segment_id
    assert body["donnees_demo"] is True
    assert "lon" in body["centroid"] and "lat" in body["centroid"]

    # Stars: every road user, before and after periods, with source and date.
    pairs = {(star["usager"], star["periode"]) for star in body["stars"]}
    assert pairs == {(user, period) for user in USAGERS for period in PERIODES}
    for star in body["stars"]:
        assert star["source"]
        assert star["date_codage"]

    # Safety attributes from segment_attribut.
    assert body["attributs"] is not None
    assert "obstacle_lateral_lt5m" in body["attributs"]
    assert "densite_accidents_fsi_km_an" in body["attributs"]
    assert body["attributs"]["source"]["nom"]

    # Score: class and colour only, never the number for a citizen.
    assert set(body["score"]) >= {"classe", "classe_label", "color"}
    assert body["score"].get("valeur") is None
    assert body["score"].get("lien") is None

    assert body["sources"]
    assert all("demo" in source for source in body["sources"])


def test_staff_get_the_score_number_and_a_link(seeded, session, client_as):
    segment_id = _first_segment_id(session)
    assert client_as("responsable").post("/risk/recompute").status_code == 200

    body = client_as("admin").get(f"/segments/{segment_id}").json()
    assert "valeur" in body["score"]
    assert 0 <= body["score"]["valeur"] <= 100
    assert body["score"]["lien"] == f"/risk/segments/{segment_id}"
    assert body["score"]["version_formule"]


def test_citoyen_never_gets_the_number_after_recompute(seeded, session, client_as):
    segment_id = _first_segment_id(session)
    assert client_as("responsable").post("/risk/recompute").status_code == 200
    body = client_as("citoyen").get(f"/segments/{segment_id}").json()
    assert body["score"].get("valeur") is None
    assert body["score"].get("lien") is None
    assert body["score"]["color"].startswith("#")


def test_unknown_segment_is_404(seeded, client_as):
    assert client_as("citoyen").get("/segments/999999999").status_code == 404
