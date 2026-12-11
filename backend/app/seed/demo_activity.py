"""Demo activity for the dashboard (Prompt 07, Part 3).

Run manually, after the base seed and a recompute:

    python -m app.seed.demo_activity

It creates, through the real services, about fifteen citizen reports in varied
categories and statuses, a few validated recommendations, and about eight
interventions covering all four statuses. It is separate from `app.seed.run`, so
pytest keeps a clean database, and it is idempotent through a `historique` marker.
Everything is created by/through the DEMO accounts (CR-09).
"""

from datetime import datetime, timezone

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import SessionLocal
from app.models import (
    Historique,
    Intervention,
    Recommandation,
    Signalement,
    Utilisateur,
)
from app.services import auth as auth_service
from app.services import interventions as intervention_service
from app.services import reports as report_service
from app.services.recommandations import generate_recommendations
from app.services.recommandations import update_status as validate_recommendation
from app.services.risk import compute_all

MARKER_ENTITY = "demo_activity"
MARKER_ID = "v1"

EXTRA_CITIZENS = (
    ("citoyen2@demo.tn", "Citoyen DEMO 2"),
    ("citoyen3@demo.tn", "Citoyen DEMO 3"),
)

# (segment code, category, description). Codes exist in the base seed.
REPORT_SPECS = (
    ("RN1-452100", "nids_de_poule", "Nids-de-poule profonds sur la voie de droite."),
    ("RN1-460100", "signalisation", "Panneau de limitation de vitesse illisible."),
    ("RN1-470100", "obstacles", "Arbre à moins de 5 m de la chaussée."),
    ("RN1-482600", "danger_pieton", "Traversée piétonne sans trottoir."),
    ("RN19-0", "eclairage", "Passage piéton non éclairé près de Médenine."),
    ("RN19-1000", "intersection", "Carrefour en T dangereux."),
    ("RN19-5000", "nids_de_poule", "Chaussée dégradée sur plusieurs mètres."),
    ("RN19-9000", "signalisation", "Marquage central effacé."),
    ("RL941-19700", "obstacles", "Poteau électrique en bord de chaussée."),
    ("RL941-25000", "danger_pieton", "Piétons exposés sans cheminement."),
    ("RL941-29000", "eclairage", "Éclairage public en panne."),
    ("RR108-1001", "intersection", "Tourne-à-gauche sans refuge."),
    ("RR108-2001", "autre_danger", "Danger signalé par un usager."),
    ("RR117-1001", "obstacles", "Glissière endommagée."),
    ("RR118-1001", "nids_de_poule", "Déformation de la chaussée."),
)


def _midpoint(session: Session, code: str) -> tuple[float, float]:
    row = session.execute(
        text(
            "SELECT ST_X(ST_Centroid(geometrie)), ST_Y(ST_Centroid(geometrie)) "
            "FROM segment WHERE code = :code"
        ),
        {"code": code},
    ).one()
    return float(row[0]), float(row[1])


def _ensure_citizen(session: Session, email: str, nom: str) -> Utilisateur:
    user = auth_service.get_user_by_email(session, email)
    if user is None:
        user = auth_service.create_user(
            session,
            nom=nom,
            email=email,
            password=settings.demo_citoyen_password,
            role="citoyen",
        )
    return user


def _already_done(session: Session) -> bool:
    return (
        session.scalar(
            select(Historique.id).where(
                Historique.entite == MARKER_ENTITY,
                Historique.identifiant == MARKER_ID,
            )
        )
        is not None
    )


def _counts(session: Session) -> dict:
    return {
        "reports": session.scalar(select(func.count()).select_from(Signalement)) or 0,
        "interventions": session.scalar(select(func.count()).select_from(Intervention)) or 0,
        "validated_recommendations": session.scalar(
            select(func.count())
            .select_from(Recommandation)
            .where(Recommandation.statut == "validee")
        )
        or 0,
    }


def run_demo_activity(session: Session) -> dict:
    """Create the demo reports, recommendations and interventions once."""
    if _already_done(session):
        return {"skipped": True, **_counts(session)}

    responsable = auth_service.get_user_by_email(session, "responsable@demo.tn")
    citoyen = auth_service.get_user_by_email(session, "citoyen@demo.tn")
    if responsable is None or citoyen is None:
        raise RuntimeError("Le seed de base doit être exécuté avant l'activité DEMO.")

    citizens = [citoyen]
    for email, nom in EXTRA_CITIZENS:
        citizens.append(_ensure_citizen(session, email, nom))

    now = datetime.now(timezone.utc)

    # --- Reports: five per citizen, then varied statuses ---
    report_ids: list[int] = []
    for index, (code, category, description) in enumerate(REPORT_SPECS):
        longitude, latitude = _midpoint(session, code)
        item = report_service.create_report(
            session,
            citizens[index % len(citizens)],
            category,
            description,
            latitude,
            longitude,
            True,
            now=now,
        )
        report_ids.append(item["id"])

    for report_id in report_ids[0:3]:
        report_service.update_status(
            session,
            report_id,
            "rejete",
            responsable,
            motif="Signalement non pertinent pour une intervention.",
            now=now,
        )
    for report_id in report_ids[3:7]:
        report_service.update_status(session, report_id, "valide", responsable, now=now)
    for report_id in report_ids[7:9]:
        report_service.update_status(session, report_id, "valide", responsable, now=now)
        report_service.update_status(session, report_id, "en_cours", responsable, now=now)
    for report_id in report_ids[9:11]:
        report_service.update_status(session, report_id, "valide", responsable, now=now)
        report_service.update_status(session, report_id, "en_cours", responsable, now=now)
        report_service.update_status(session, report_id, "resolu", responsable, now=now)

    # --- Recomputed scores and validated recommendations ---
    compute_all(session, utilisateur_id=responsable.id)
    generate_recommendations(session, utilisateur_id=responsable.id)

    recommendations = list(
        session.scalars(
            select(Recommandation)
            .where(
                Recommandation.statut == "proposee",
                Recommandation.contre_mesure_id.is_not(None),
            )
            .order_by(Recommandation.id)
            .limit(8)
        )
    )
    for recommendation in recommendations:
        validate_recommendation(
            session, recommendation.id, "validee", responsable
        )

    # --- Interventions covering the four statuses ---
    for index, recommendation in enumerate(recommendations):
        item = intervention_service.create_intervention(
            session,
            recommendation.id,
            responsable,
            responsable_id=responsable.id,
            now=now,
        )
        intervention_id = item["id"]
        if index in (2, 3):
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="planifiee", now=now
            )
        elif index in (4, 5):
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="planifiee", now=now
            )
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="en_cours", now=now
            )
        elif index in (6, 7):
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="planifiee", now=now
            )
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="en_cours", now=now
            )
            intervention_service.update_intervention(
                session, intervention_id, responsable, statut="terminee", now=now
            )

    session.add(
        Historique(
            entite=MARKER_ENTITY,
            identifiant=MARKER_ID,
            ancienne_valeur=None,
            nouvelle_valeur=(
                "DEMO – activité de démonstration : signalements, recommandations "
                "validées et interventions"
            ),
            utilisateur_id=responsable.id,
        )
    )
    session.flush()
    return {"skipped": False, **_counts(session)}


def main() -> None:
    """Entry point: `python -m app.seed.demo_activity`."""
    with SessionLocal() as session:
        result = run_demo_activity(session)
        session.commit()
    print(f"Activité DEMO terminée. {result}")


if __name__ == "__main__":
    main()
