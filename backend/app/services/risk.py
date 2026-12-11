"""Risk score persistence and reads (module 4).

Pure computation lives in `risk_score.py`; this module only loads the data in
bulk (no N+1), stores one current `risque` row per segment and reads it back for
the API. Every recompute writes one `historique` row with the counts.
"""

import json

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import (
    Etoiles,
    Historique,
    Parametre,
    Risque,
    Route,
    Segment,
    SegmentAttribut,
    Signalement,
)
from app.services.risk_score import FORMULA_VERSION, RiskInputs, compute_score

# Report statuses that count as validated for the score (CR-14).
VALIDATED_REPORT_STATUSES = ("valide", "en_cours", "resolu")


def load_parameters(session: Session) -> dict[str, str]:
    """Current (highest version) value of every parameter, as strings."""
    latest = (
        select(Parametre.cle, func.max(Parametre.version).label("version"))
        .group_by(Parametre.cle)
        .subquery()
    )
    rows = session.execute(
        select(Parametre.cle, Parametre.valeur).join(
            latest,
            (Parametre.cle == latest.c.cle) & (Parametre.version == latest.c.version),
        )
    )
    return {cle: valeur for cle, valeur in rows}


def _stars_subquery():
    """Latest imported `avant` occupant stars per segment (read only, CR-02)."""
    return (
        select(Etoiles.segment_id, Etoiles.nombre_etoiles)
        .where(Etoiles.usager == "occupant", Etoiles.periode == "avant")
        .subquery()
    )


def _reports_subquery():
    """Count of validated, in-progress or resolved reports per segment."""
    return (
        select(Signalement.segment_id, func.count().label("nb"))
        .where(Signalement.statut.in_(VALIDATED_REPORT_STATUSES))
        .group_by(Signalement.segment_id)
        .subquery()
    )


def _inputs_from_row(
    segment: Segment, attribut: SegmentAttribut | None, stars, report_count
) -> RiskInputs:
    """Build the score inputs from one joined row."""
    if attribut is None:
        return RiskInputs(
            vitesse_limite=segment.vitesse_limite,
            vitesse_v85=segment.vitesse_v85,
            etoiles_occupant_avant=stars,
            nb_signalements_valides=report_count or 0,
        )
    return RiskInputs(
        vitesse_limite=segment.vitesse_limite,
        vitesse_v85=segment.vitesse_v85,
        etoiles_occupant_avant=stars,
        densite_accidents_fsi_km_an=attribut.densite_accidents_fsi_km_an,
        nb_signalements_valides=report_count or 0,
        obstacle_lateral_lt5m=attribut.obstacle_lateral_lt5m,
        glissiere_queue_de_carpe=attribut.glissiere_queue_de_carpe,
        courbe_vitesse_gt80=attribut.courbe_vitesse_gt80,
        carrefour_t_tag_droite=attribut.carrefour_T_tag_droite,
        traversee_pieton_m=attribut.traversee_pieton_m,
        pieton_sans_trottoir_gt40=attribut.pieton_sans_trottoir_gt40,
    )


def compute_all(
    session: Session,
    route_code: str | None = None,
    utilisateur_id: int | None = None,
    segment_id: int | None = None,
) -> dict:
    """Recompute every segment (optionally one route or one segment).

    Idempotent: the previous `risque` rows of the target segments are replaced.
    """
    params = load_parameters(session)
    stars = _stars_subquery()
    reports = _reports_subquery()

    statement = (
        select(
            Segment,
            Route.code.label("route_code"),
            SegmentAttribut,
            stars.c.nombre_etoiles,
            func.coalesce(reports.c.nb, 0),
        )
        .join(Route, Route.id == Segment.route_id)
        .outerjoin(SegmentAttribut, SegmentAttribut.segment_id == Segment.id)
        .outerjoin(stars, stars.c.segment_id == Segment.id)
        .outerjoin(reports, reports.c.segment_id == Segment.id)
        .order_by(Segment.id)
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if segment_id is not None:
        statement = statement.where(Segment.id == segment_id)

    rows = session.execute(statement).all()
    segment_ids = [row[0].id for row in rows]
    if segment_ids:
        session.execute(delete(Risque).where(Risque.segment_id.in_(segment_ids)))

    class_counts = {key: 0 for key in ("vert", "jaune", "orange", "rouge", "noir")}
    incomplete = 0
    for segment, _route_code, attribut, stars_value, report_count in rows:
        inputs = _inputs_from_row(segment, attribut, stars_value, report_count)
        result = compute_score(inputs, params)
        class_counts[result["classe"]] += 1
        if result["donnees_incompletes"]:
            incomplete += 1
        session.add(
            Risque(
                segment_id=segment.id,
                score=result["score"],
                classe=result["classe"],
                detail_facteurs=json.loads(json.dumps(result)),
                version_formule=result["version_formule"],
            )
        )

    summary = {
        "segments": len(rows),
        "classes": class_counts,
        "donnees_incompletes": incomplete,
        "version_formule": FORMULA_VERSION,
        "route": route_code,
        "segment_id": segment_id,
    }
    identifiant = (
        f"segment:{segment_id}"
        if segment_id is not None
        else (route_code or "*")
    )
    session.add(
        Historique(
            entite="risque",
            identifiant=identifiant,
            ancienne_valeur=None,
            nouvelle_valeur=json.dumps(
                {
                    "segments": summary["segments"],
                    "classes": class_counts,
                    "donnees_incompletes": incomplete,
                    "version_formule": FORMULA_VERSION,
                },
                ensure_ascii=False,
            ),
            utilisateur_id=utilisateur_id,
        )
    )
    session.flush()
    return summary


def recompute_segment(
    session: Session, segment_id: int, utilisateur_id: int | None = None
) -> dict:
    """Recompute one segment only (used after a report is validated)."""
    return compute_all(session, segment_id=segment_id, utilisateur_id=utilisateur_id)


def get_risk(session: Session, segment_id: int) -> tuple[Risque, Segment, str] | None:
    """The current risk row of a segment, with the segment and its route code."""
    return session.execute(
        select(Risque, Segment, Route.code)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .where(Risque.segment_id == segment_id)
        .order_by(Risque.date.desc(), Risque.id.desc())
        .limit(1)
    ).first()


def list_risks(
    session: Session,
    route_code: str | None = None,
    classe: str | None = None,
    donnees_incompletes: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Paginated risks, sorted by score descending."""
    statement = (
        select(Risque, Segment, Route.code)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .order_by(Risque.score.desc(), Segment.code)
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if classe is not None:
        statement = statement.where(Risque.classe == classe)

    rows = session.execute(statement).all()
    items = [
        {
            "segment_id": segment.id,
            "segment_code": segment.code,
            "route": route_code_of_segment,
            "pk_debut": segment.pk_label,
            "score": risk.score,
            "classe": risk.classe,
            "classe_label": (risk.detail_facteurs or {}).get("classe_label"),
            "color": (risk.detail_facteurs or {}).get("color"),
            "donnees_incompletes": (risk.detail_facteurs or {}).get(
                "donnees_incompletes", False
            ),
            "version_formule": risk.version_formule,
            "date": risk.date,
        }
        for risk, segment, route_code_of_segment in rows
        if donnees_incompletes is None
        or bool((risk.detail_facteurs or {}).get("donnees_incompletes", False))
        == donnees_incompletes
    ]
    return items[offset : offset + limit], len(items)
