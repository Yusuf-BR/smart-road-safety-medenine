"""POST /interventions: validation, defaults, roles and the active guard."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.models import Risque
from app.services.recommandations import recommendation_cost
from app.services.recommandations import update_status as change_recommandation
from tests.intervention_helpers import (
    advance,
    create_intervention,
    prepare_recommendations,
    prepare_validated_recommendations,
    seeded_responsable,
    validate,
)


def test_roles_on_create(seeded, session, client_as):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    payload = {"recommandation_id": recommendation.id}

    assert TestClient(app).post("/interventions", json=payload).status_code == 401
    assert client_as("citoyen").post("/interventions", json=payload).status_code == 403
    assert client_as("admin").post("/interventions", json=payload).status_code == 403
    assert (
        client_as("responsable").post("/interventions", json=payload).status_code == 201
    )


def test_only_a_validated_recommendation_can_be_used(seeded, session, client_as):
    acteur = seeded_responsable(session)
    recommendations = prepare_recommendations(session, count=2)
    client = client_as("responsable")

    proposed = create_intervention(client, recommendations[0].id)
    assert proposed.status_code == 409

    change_recommandation(
        session,
        recommendations[1].id,
        "rejetee",
        acteur,
        motif="Non pertinent.",
    )
    session.flush()
    rejected = create_intervention(client, recommendations[1].id)
    assert rejected.status_code == 409

    validate(session, recommendations[0], acteur)
    accepted = create_intervention(client, recommendations[0].id)
    assert accepted.status_code == 201, accepted.text


def test_one_active_intervention_per_recommendation(seeded, session, client_as):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    client = client_as("responsable")

    first = create_intervention(client, recommendation.id)
    assert first.status_code == 201, first.text
    assert create_intervention(client, recommendation.id).status_code == 409

    for response in advance(client, first.json()["id"], "planifiee", "en_cours", "terminee"):
        assert response.status_code == 200, response.text

    # Once the previous intervention is finished, a new one is allowed.
    assert create_intervention(client, recommendation.id).status_code == 201


def test_defaults_come_from_the_recommendation_and_the_risk_class(
    seeded, session, client_as
):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    risk = session.scalars(
        select(Risque)
        .where(Risque.segment_id == recommendation.segment_id)
        .order_by(Risque.date.desc(), Risque.id.desc())
    ).first()
    class_index = (risk.detail_facteurs or {}).get("classe_index") if risk else None
    expected_priority = (
        "haute" if class_index in (4, 5) else "moyenne" if class_index == 3 else "basse"
    )
    expected_cost = recommendation_cost(session, recommendation)

    item = create_intervention(client_as("responsable"), recommendation.id).json()

    assert item["priorite"] == expected_priority
    assert item["statut"] == "a_planifier"
    assert item["score_avant"] == risk.score
    if expected_cost is None:
        assert item["cout_estime"] is None
    else:
        assert item["cout_estime"] == pytest.approx(expected_cost)
    assert item["responsable"] is None
    assert item["recodification_recommandee"] is False
    assert item["date_cloture"] is None


def test_explicit_values_are_kept(seeded, session, client_as, make_user):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    responsable = make_user("responsable")

    response = create_intervention(
        client_as("responsable"),
        recommendation.id,
        priorite="haute",
        cout_estime=1234.5,
        responsable_id=responsable.id,
    )
    assert response.status_code == 201, response.text
    item = response.json()
    assert item["priorite"] == "haute"
    assert item["cout_estime"] == pytest.approx(1234.5)
    assert item["responsable"]["id"] == responsable.id


def test_invalid_responsable_is_rejected(seeded, session, client_as, make_user):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    client = client_as("responsable")
    citoyen = make_user("citoyen")
    inactive = make_user("responsable", actif=False)

    assert create_intervention(client, recommendation.id, responsable_id=citoyen.id).status_code == 422
    assert create_intervention(client, recommendation.id, responsable_id=inactive.id).status_code == 422
    assert create_intervention(client, recommendation.id, responsable_id=999999).status_code == 422


def test_unknown_recommendation_is_404(seeded, client_as):
    assert create_intervention(client_as("responsable"), 999999).status_code == 404
