"""Demo activity seed: idempotent, DEMO-labelled, all statuses (Prompt 07)."""

import hashlib

from sqlalchemy import func, select

from app.models import (
    Etoiles,
    Historique,
    Intervention,
    Recommandation,
    Route,
    Segment,
    SegmentAttribut,
    Signalement,
    Utilisateur,
)
from app.seed.demo_activity import MARKER_ENTITY, MARKER_ID, run_demo_activity


def _base_counts(session) -> dict:
    return {
        "routes": session.scalar(select(func.count()).select_from(Route)),
        "segments": session.scalar(select(func.count()).select_from(Segment)),
        "etoiles": session.scalar(select(func.count()).select_from(Etoiles)),
        "attributs": session.scalar(select(func.count()).select_from(SegmentAttribut)),
    }


def _star_checksum(session) -> str:
    rows = session.execute(
        select(
            Etoiles.id,
            Etoiles.segment_id,
            Etoiles.usager,
            Etoiles.nombre_etoiles,
            Etoiles.periode,
        ).order_by(Etoiles.id)
    ).all()
    return hashlib.sha256(
        repr([tuple(row) for row in rows]).encode("utf-8")
    ).hexdigest()


def test_demo_activity_is_idempotent_and_labelled(seeded, session):
    before = _base_counts(session)
    stars_before = _star_checksum(session)

    first = run_demo_activity(session)
    assert first["skipped"] is False
    session.expire_all()

    reports = session.scalars(
        select(Signalement)
        .join(Utilisateur, Utilisateur.id == Signalement.utilisateur_id)
        .where(Utilisateur.nom.like("%DEMO%"))
    ).all()
    assert len(reports) >= 15
    assert {report.statut for report in reports} >= {
        "en_attente",
        "valide",
        "rejete",
        "en_cours",
        "resolu",
    }

    interventions = session.scalars(select(Intervention)).all()
    assert len(interventions) == 8
    assert {intervention.statut for intervention in interventions} == {
        "a_planifier",
        "planifiee",
        "en_cours",
        "terminee",
    }

    responsable = session.scalars(
        select(Utilisateur).where(Utilisateur.email == "responsable@demo.tn")
    ).one()
    recommendation_ids = {
        intervention.recommandation_id for intervention in interventions
    }
    recommendations = session.scalars(
        select(Recommandation).where(Recommandation.id.in_(recommendation_ids))
    ).all()
    assert {recommendation.valide_par for recommendation in recommendations} == {
        responsable.id
    }

    marker = session.scalars(
        select(Historique).where(
            Historique.entite == MARKER_ENTITY,
            Historique.identifiant == MARKER_ID,
        )
    ).first()
    assert marker is not None
    assert "DEMO" in marker.nouvelle_valeur

    # The base seed data is untouched.
    assert _base_counts(session) == before
    assert _star_checksum(session) == stars_before

    report_count = session.scalar(select(func.count()).select_from(Signalement))
    intervention_count = session.scalar(select(func.count()).select_from(Intervention))

    second = run_demo_activity(session)
    assert second["skipped"] is True
    session.expire_all()
    assert session.scalar(select(func.count()).select_from(Signalement)) == report_count
    assert session.scalar(select(func.count()).select_from(Intervention)) == intervention_count
