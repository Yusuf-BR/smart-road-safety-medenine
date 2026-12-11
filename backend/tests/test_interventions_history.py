"""Intervention history endpoint and journal rows (TB-05)."""

from app.main import app
from fastapi.testclient import TestClient

from tests.intervention_helpers import (
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def test_every_change_is_journalled_in_order(seeded, session, client_as):
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    created = create_intervention(client, recommendation.id)
    assert created.status_code == 201, created.text
    intervention_id = created.json()["id"]

    for statut in ("planifiee", "en_cours", "terminee"):
        assert (
            client.patch(
                f"/interventions/{intervention_id}", json={"statut": statut}
            ).status_code
            == 200
        )

    response = client_as("admin").get(
        f"/interventions/{intervention_id}/history"
    )
    assert response.status_code == 200, response.text
    items = response.json()["items"]

    assert len(items) >= 4
    assert "creation" in items[0]["nouvelle_valeur"]
    transitions = [
        (item["ancienne_valeur"], item["nouvelle_valeur"]) for item in items
    ]
    assert ("statut=a_planifier", "statut=planifiee") in transitions
    assert ("statut=planifiee", "statut=en_cours") in transitions
    assert ("statut=en_cours", "statut=terminee") in transitions

    for item in items:
        assert item["utilisateur_id"] is not None
        assert item["utilisateur_nom"]
        assert item["date"] is not None


def test_history_roles_and_404(seeded, session, client_as):
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    intervention_id = create_intervention(client, recommendation.id).json()["id"]

    assert (
        TestClient(app)
        .get(f"/interventions/{intervention_id}/history")
        .status_code
        == 401
    )
    assert (
        client_as("citoyen")
        .get(f"/interventions/{intervention_id}/history")
        .status_code
        == 403
    )
    assert (
        client_as("admin")
        .get(f"/interventions/{intervention_id}/history")
        .status_code
        == 200
    )
    assert (
        client_as("responsable")
        .get("/interventions/999999/history")
        .status_code
        == 404
    )
