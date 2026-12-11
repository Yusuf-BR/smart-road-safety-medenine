"""Intervention tracking table: joined fields, filters and pagination (TB-02, TB-08)."""

from app.main import app
from fastapi.testclient import TestClient

from tests.intervention_helpers import (
    advance,
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def _setup(session, client_as, make_user):
    acteur = seeded_responsable(session)
    client = client_as("responsable")
    reco_rn1 = prepare_validated_recommendations(
        session, acteur, count=1, route_code="RN1"
    )[0]
    reco_rn19 = prepare_validated_recommendations(
        session, acteur, count=1, route_code="RN19"
    )[0]
    responsable_1 = make_user("responsable")
    responsable_2 = make_user("responsable")
    first = create_intervention(
        client, reco_rn1.id, responsable_id=responsable_1.id
    ).json()
    second = create_intervention(
        client, reco_rn19.id, responsable_id=responsable_2.id
    ).json()
    for response in advance(client, second["id"], "planifiee", "en_cours", "terminee"):
        assert response.status_code == 200, response.text
    return first, second, responsable_1, responsable_2


def test_joined_fields_are_present(seeded, session, client_as, make_user):
    first, _second, responsable_1, _ = _setup(session, client_as, make_user)
    body = client_as("admin").get("/interventions").json()

    assert body["total"] >= 2
    item = next(entry for entry in body["items"] if entry["id"] == first["id"])
    assert item["segment_code"]
    assert item["route"] == "RN1"
    assert item["danger"]["regle"]
    assert item["danger"]["justification"]
    assert item["contre_mesure"]["id_irap"] is not None
    assert item["contre_mesure"]["libelle"]
    assert item["priorite"] in ("haute", "moyenne", "basse")
    assert item["responsable"]["id"] == responsable_1.id
    assert item["statut"] == "a_planifier"
    assert item["score_avant"] is not None


def test_filters_and_combinations(seeded, session, client_as, make_user):
    first, second, responsable_1, _ = _setup(session, client_as, make_user)
    client = client_as("admin")

    rn1 = client.get("/interventions", params={"route": "RN1"}).json()
    assert rn1["total"] >= 1
    assert all(item["route"] == "RN1" for item in rn1["items"])
    assert any(item["id"] == first["id"] for item in rn1["items"])
    assert all(item["id"] != second["id"] for item in rn1["items"])

    finished = client.get("/interventions", params={"statut": "terminee"}).json()
    assert any(item["id"] == second["id"] for item in finished["items"])
    assert all(item["statut"] == "terminee" for item in finished["items"])

    by_responsable = client.get(
        "/interventions", params={"responsable_id": responsable_1.id}
    ).json()
    assert any(item["id"] == first["id"] for item in by_responsable["items"])
    assert all(
        item["responsable"]["id"] == responsable_1.id
        for item in by_responsable["items"]
    )

    wide = client.get(
        "/interventions",
        params={"date_from": "2020-01-01", "date_to": "2100-01-01"},
    ).json()
    assert wide["total"] >= 2
    future = client.get(
        "/interventions", params={"date_from": "2100-01-01"}
    ).json()
    assert future["total"] == 0

    combined = client.get(
        "/interventions", params={"route": "RN19", "statut": "terminee"}
    ).json()
    assert any(item["id"] == second["id"] for item in combined["items"])
    assert all(
        item["route"] == "RN19" and item["statut"] == "terminee"
        for item in combined["items"]
    )


def test_pagination_and_roles(seeded, session, client_as, make_user):
    _setup(session, client_as, make_user)

    page = client_as("admin").get(
        "/interventions", params={"limit": 1, "offset": 0}
    ).json()
    assert len(page["items"]) == 1
    assert page["total"] >= 2
    assert page["limit"] == 1
    assert page["offset"] == 0

    assert TestClient(app).get("/interventions").status_code == 401
    assert client_as("citoyen").get("/interventions").status_code == 403
    assert client_as("responsable").get("/interventions").status_code == 200
