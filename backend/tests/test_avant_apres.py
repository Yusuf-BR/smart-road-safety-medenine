"""Optional TB-09: imported stars before/after plus score snapshot."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Risque
from app.services.risk_score import MENTION
from tests.intervention_helpers import (
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def test_avant_apres_returns_stars_and_scores(seeded, session, client_as):
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    intervention = create_intervention(client, recommendation.id)
    assert intervention.status_code == 201, intervention.text
    intervention_id = intervention.json()["id"]

    body = client.get(f"/interventions/{intervention_id}/avant-apres").json()
    assert body["intervention_id"] == intervention_id
    assert body["score_avant"] == intervention.json()["score_avant"]

    risk = session.scalars(
        select(Risque)
        .where(Risque.segment_id == intervention.json()["segment_id"])
        .order_by(Risque.date.desc(), Risque.id.desc())
    ).first()
    assert body["score_actuel"] == risk.score

    assert len(body["stars"]) == 4
    for star in body["stars"]:
        assert star["avant"] is not None
        assert star["apres"] is not None
        assert star["avant"]["nombre_etoiles"] in (1, 2, 3, 4, 5)
        assert star["avant"]["source"]
        assert star["avant"]["date_codage"]

    assert body["mention"] == MENTION
    assert "VIDA" in body["note"]
    assert "décision" in body["note"]


def test_avant_apres_roles_and_404(seeded, session, client_as):
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    intervention_id = create_intervention(client, recommendation.id).json()["id"]

    assert (
        TestClient(app)
        .get(f"/interventions/{intervention_id}/avant-apres")
        .status_code
        == 401
    )
    assert (
        client_as("citoyen")
        .get(f"/interventions/{intervention_id}/avant-apres")
        .status_code
        == 403
    )
    assert (
        client_as("admin")
        .get(f"/interventions/{intervention_id}/avant-apres")
        .status_code
        == 200
    )
    assert (
        client_as("responsable")
        .get("/interventions/999999/avant-apres")
        .status_code
        == 404
    )
