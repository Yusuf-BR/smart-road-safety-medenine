"""Intervention workflow: strict status order, roles and closing (TB-03, TB-04)."""

from app.main import app
from fastapi.testclient import TestClient

from tests.intervention_helpers import (
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def _new_intervention(client, session) -> int:
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    response = create_intervention(client, recommendation.id)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_only_a_responsable_may_patch(seeded, session, client_as):
    intervention_id = _new_intervention(client_as("responsable"), session)
    payload = {"statut": "planifiee"}

    assert (
        TestClient(app)
        .patch(f"/interventions/{intervention_id}", json=payload)
        .status_code
        == 401
    )
    assert (
        client_as("citoyen")
        .patch(f"/interventions/{intervention_id}", json=payload)
        .status_code
        == 403
    )
    assert (
        client_as("admin")
        .patch(f"/interventions/{intervention_id}", json=payload)
        .status_code
        == 403
    )
    assert (
        client_as("responsable")
        .patch(f"/interventions/{intervention_id}", json=payload)
        .status_code
        == 200
    )


def test_illegal_jumps_are_409(seeded, session, client_as):
    client = client_as("responsable")
    intervention_id = _new_intervention(client, session)

    assert client.patch(
        f"/interventions/{intervention_id}", json={"statut": "en_cours"}
    ).status_code == 409
    assert client.patch(
        f"/interventions/{intervention_id}", json={"statut": "terminee"}
    ).status_code == 409
    assert client.patch(
        f"/interventions/{intervention_id}", json={"statut": "a_planifier"}
    ).status_code == 409


def test_full_legal_flow_and_closing(seeded, session, client_as):
    client = client_as("responsable")
    intervention_id = _new_intervention(client, session)

    planned = client.patch(
        f"/interventions/{intervention_id}", json={"statut": "planifiee"}
    )
    assert planned.status_code == 200, planned.text
    assert planned.json()["statut"] == "planifiee"
    assert planned.json()["date_debut"] is None

    ongoing = client.patch(
        f"/interventions/{intervention_id}", json={"statut": "en_cours"}
    )
    assert ongoing.status_code == 200, ongoing.text
    assert ongoing.json()["date_debut"] is not None

    finished = client.patch(
        f"/interventions/{intervention_id}", json={"statut": "terminee"}
    )
    assert finished.status_code == 200, finished.text
    assert finished.json()["statut"] == "terminee"
    assert finished.json()["date_cloture"] is not None
    assert finished.json()["recodification_recommandee"] is True

    after = client.patch(
        f"/interventions/{intervention_id}", json={"statut": "a_planifier"}
    )
    assert after.status_code == 409


def test_fields_can_be_edited_without_moving_the_status(
    seeded, session, client_as, make_user
):
    client = client_as("responsable")
    intervention_id = _new_intervention(client, session)
    responsable = make_user("responsable")

    response = client.patch(
        f"/interventions/{intervention_id}",
        json={"priorite": "basse", "cout_estime": 100.0, "responsable_id": responsable.id},
    )
    assert response.status_code == 200, response.text
    item = response.json()
    assert item["statut"] == "a_planifier"
    assert item["priorite"] == "basse"
    assert item["cout_estime"] == 100.0
    assert item["responsable"]["id"] == responsable.id
