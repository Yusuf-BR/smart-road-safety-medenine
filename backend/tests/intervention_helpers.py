"""Helpers for the intervention and dashboard tests (Prompt 07)."""

from sqlalchemy import select

from app.models import Recommandation, Route, Segment, Utilisateur
from app.services.recommandations import generate_recommendations
from app.services.recommandations import update_status as validate_recommandation
from app.services.risk import compute_all


def seeded_responsable(session) -> Utilisateur:
    """The seeded DEMO responsable, used as the validating actor."""
    return session.scalars(
        select(Utilisateur)
        .where(Utilisateur.role == "responsable")
        .order_by(Utilisateur.id)
    ).first()


def prepare_recommendations(
    session, count: int = 1, route_code: str | None = None
) -> list[Recommandation]:
    """Recompute scores and return `count` proposed recommendations with a countermeasure."""
    compute_all(session)
    generate_recommendations(session)
    session.flush()

    statement = (
        select(Recommandation)
        .join(Segment, Segment.id == Recommandation.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .where(
            Recommandation.statut == "proposee",
            Recommandation.contre_mesure_id.is_not(None),
        )
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    statement = statement.order_by(Recommandation.id).limit(count)
    return list(session.scalars(statement))


def validate(session, recommendation: Recommandation, acteur: Utilisateur) -> None:
    validate_recommandation(session, recommendation.id, "validee", acteur)
    session.flush()


def prepare_validated_recommendations(
    session, acteur: Utilisateur, count: int = 1, route_code: str | None = None
) -> list[Recommandation]:
    recommendations = prepare_recommendations(
        session, count=count, route_code=route_code
    )
    for recommendation in recommendations:
        validate(session, recommendation, acteur)
    return recommendations


def create_intervention(client, recommandation_id: int, **overrides):
    return client.post(
        "/interventions", json={"recommandation_id": recommandation_id, **overrides}
    )


def advance(client, intervention_id: int, *statuses):
    """PATCH an intervention through the given statuses, returning the responses."""
    responses = []
    for statut in statuses:
        responses.append(
            client.patch(f"/interventions/{intervention_id}", json={"statut": statut})
        )
    return responses
