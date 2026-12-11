"""Recommendation generation and human validation (CR-11).

Generation only ever creates `proposee` rows and never changes an existing one.
The only path to `validee` or `rejetee` is `update_status`, which refuses a caller
that is not a `responsable` (defence in depth, besides the router guard).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ContreMesure,
    Etoiles,
    Historique,
    PlanReferenceIrap,
    Recommandation,
    Risque,
    Route,
    Segment,
    SegmentAttribut,
    Utilisateur,
)
from app.services.recommendation_rules import (
    BCR_LABEL,
    RULE_COUNTERMEASURES,
    RuleContext,
    estimate_cost,
    evaluate_rules,
    is_qualified,
    reference_bcr,
)
from app.services.risk import load_parameters
from app.services.speed import retained_speed

VALID_STATUSES = ("validee", "rejetee")


class RecommendationError(Exception):
    """Base class for recommendation workflow errors."""


class RecommendationNotFound(RecommendationError):
    """No recommendation with this id."""


class InvalidTransition(RecommendationError):
    """The recommendation is not in `proposee` any more."""


class MissingMotif(RecommendationError):
    """A rejection must carry a motif."""


class NotResponsable(PermissionError):
    """Only a `responsable` may validate or reject a recommendation (CR-11)."""


def _context(segment: Segment, attribut: SegmentAttribut | None, params: dict) -> RuleContext:
    """Rule context from a segment and its attributes."""
    if attribut is None:
        return RuleContext(
            retained_speed=retained_speed(segment.vitesse_limite, segment.vitesse_v85),
            v85=segment.vitesse_v85,
        )
    return RuleContext(
        retained_speed=retained_speed(segment.vitesse_limite, segment.vitesse_v85),
        v85=segment.vitesse_v85,
        obstacle_lateral_lt5m=attribut.obstacle_lateral_lt5m,
        courbe_vitesse_gt80=attribut.courbe_vitesse_gt80,
        accotement_non_revetu=attribut.accotement_non_revetu,
        glissiere_queue_de_carpe=attribut.glissiere_queue_de_carpe,
        carrefour_T_tag_droite=attribut.carrefour_T_tag_droite,
        traversee_pieton_m=attribut.traversee_pieton_m,
        pieton_sans_trottoir_gt40=attribut.pieton_sans_trottoir_gt40,
        zone_urbaine_etroite=attribut.zone_urbaine_etroite,
        marquage_degrade=attribut.marquage_degrade,
        passage_pieton_non_eclaire=attribut.passage_pieton_non_eclaire,
        route_3_voies_illisible=attribut.route_3_voies_illisible,
    )


def generate_recommendations(
    session: Session, utilisateur_id: int | None = None
) -> dict:
    """Run the rules on every computed segment. Idempotent per (segment, rule).

    Existing recommendations keep their status: a validated one is never reset.
    """
    params = load_parameters(session)
    cat_ids = {
        id_irap: pk
        for pk, id_irap in session.execute(select(ContreMesure.id, ContreMesure.id_irap))
    }
    existing = {
        (segment_id, regle)
        for segment_id, regle in session.execute(
            select(Recommandation.segment_id, Recommandation.regle)
        ).all()
    }

    stars = (
        select(Etoiles.segment_id, Etoiles.nombre_etoiles)
        .where(Etoiles.usager == "occupant", Etoiles.periode == "avant")
        .subquery()
    )
    rows = session.execute(
        select(Segment, SegmentAttribut, Risque, stars.c.nombre_etoiles)
        .join(Risque, Risque.segment_id == Segment.id)
        .outerjoin(SegmentAttribut, SegmentAttribut.segment_id == Segment.id)
        .outerjoin(stars, stars.c.segment_id == Segment.id)
        .order_by(Segment.id)
    ).all()

    created = 0
    skipped = 0
    for segment, attribut, _risk, _stars in rows:
        hits = evaluate_rules(_context(segment, attribut, params), params)
        for hit in hits:
            if (segment.id, hit.regle) in existing:
                skipped += 1
                continue
            session.add(
                Recommandation(
                    segment_id=segment.id,
                    contre_mesure_id=(
                        cat_ids.get(hit.contre_mesure_id)
                        if hit.contre_mesure_id is not None
                        else None
                    ),
                    regle=hit.regle,
                    justification=hit.justification,
                    statut="proposee",
                )
            )
            existing.add((segment.id, hit.regle))
            created += 1

    session.add(
        Historique(
            entite="recommandation",
            identifiant="generation",
            ancienne_valeur=None,
            nouvelle_valeur=f"creees={created};ignorees={skipped}",
            utilisateur_id=utilisateur_id,
        )
    )
    session.flush()
    return {"created": created, "skipped": skipped}


def _plan_bcr(session: Session) -> dict[int, int]:
    """Table 5 BCR per line number (rang)."""
    return {
        rang: bcr
        for rang, bcr in session.execute(
            select(PlanReferenceIrap.rang, PlanReferenceIrap.bcr)
        )
    }


def _serialize(
    recommendation: Recommandation,
    segment: Segment,
    route_code: str,
    score: float | None,
    contre_mesure: ContreMesure | None,
    cat_by_irap: dict[int, ContreMesure],
    plan_bcr: dict[int, int],
    params: dict,
) -> dict:
    """One API item: rule, justification, countermeasure, cost, BCR, status."""
    nb_voies = int(float(params["nb_voies_defaut"]))
    price = float(contre_mesure.cout_ttc) if contre_mesure and contre_mesure.cout_ttc is not None else None
    cost = estimate_cost(
        segment.longueur,
        contre_mesure.unite if contre_mesure else None,
        price,
        nb_voies,
    ) if contre_mesure else None
    bcr_value = reference_bcr(
        contre_mesure.id_irap if contre_mesure else None, plan_bcr
    )
    alternatives = [
        cat_by_irap[irap].libelle
        for irap in RULE_COUNTERMEASURES.get(recommendation.regle, (None, ()))[1]
        if irap in cat_by_irap
    ]
    return {
        "id": recommendation.id,
        "segment_id": recommendation.segment_id,
        "segment_code": segment.code,
        "route": route_code,
        "regle": recommendation.regle,
        "justification": recommendation.justification,
        "statut": recommendation.statut,
        "score": score,
        "contre_mesure": (
            {
                "id_irap": contre_mesure.id_irap,
                "libelle": contre_mesure.libelle,
                "unite": contre_mesure.unite,
                "duree_service": contre_mesure.duree_service,
                "cout_ttc": price,
            }
            if contre_mesure
            else None
        ),
        "alternatives": alternatives,
        "cout_estime": cost,
        "bcr": bcr_value,
        "bcr_label": BCR_LABEL,
        "qualifie": is_qualified(bcr_value, params),
        "valide_par": recommendation.valide_par,
        "date": recommendation.date,
    }


def recommendation_cost(session: Session, recommendation: Recommandation) -> float | None:
    """Indicative cost of a recommendation's countermeasure (AR-10).

    Reused by the intervention module so the default cost is computed exactly as
    the recommendation list shows it. Null when there is no countermeasure, no
    price, or no segment.
    """
    if recommendation.contre_mesure_id is None:
        return None
    contre_mesure = session.get(ContreMesure, recommendation.contre_mesure_id)
    segment = session.get(Segment, recommendation.segment_id)
    if contre_mesure is None or segment is None:
        return None
    params = load_parameters(session)
    nb_voies = int(float(params["nb_voies_defaut"]))
    price = float(contre_mesure.cout_ttc) if contre_mesure.cout_ttc is not None else None
    return estimate_cost(segment.longueur, contre_mesure.unite, price, nb_voies)


def list_recommendations(
    session: Session,
    route_code: str | None = None,
    statut: str | None = None,
    regle: str | None = None,
    segment_id: int | None = None,
    sort: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Recommendations with filters and an optional priority sort."""
    params = load_parameters(session)
    plan_bcr = _plan_bcr(session)
    cat_by_irap = {cm.id_irap: cm for cm in session.scalars(select(ContreMesure))}

    statement = (
        select(Recommandation, Segment, Route.code, Risque.score, ContreMesure)
        .join(Segment, Segment.id == Recommandation.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .outerjoin(Risque, Risque.segment_id == Recommandation.segment_id)
        .outerjoin(ContreMesure, ContreMesure.id == Recommandation.contre_mesure_id)
        .order_by(Recommandation.id)
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if statut is not None:
        statement = statement.where(Recommandation.statut == statut)
    if regle is not None:
        statement = statement.where(Recommandation.regle == regle)
    if segment_id is not None:
        statement = statement.where(Recommandation.segment_id == segment_id)

    items = [
        _serialize(recommendation, segment, route, score, cm, cat_by_irap, plan_bcr, params)
        for recommendation, segment, route, score, cm in session.execute(statement).all()
    ]
    if sort == "priorite":
        items.sort(
            key=lambda item: (
                -(item["score"] or 0),
                -(item["bcr"] if item["bcr"] is not None else -1),
                item["id"],
            )
        )
    return items[offset : offset + limit], len(items)


def update_status(
    session: Session,
    recommendation_id: int,
    statut: str,
    acteur: Utilisateur | None,
    motif: str | None = None,
) -> Recommandation:
    """Validate or reject one recommendation (CR-11).

    Raises `NotResponsable` for any other role, `InvalidTransition` when the row
    is not `proposee`, and `MissingMotif` when a rejection has no motif.
    """
    if acteur is None or acteur.role != "responsable":
        raise NotResponsable("Seul un responsable peut valider ou rejeter (CR-11).")
    if statut not in VALID_STATUSES:
        raise RecommendationError("statut doit être 'validee' ou 'rejetee'")
    recommendation = session.get(Recommandation, recommendation_id)
    if recommendation is None:
        raise RecommendationNotFound(f"recommandation {recommendation_id} introuvable")
    if recommendation.statut != "proposee":
        raise InvalidTransition(
            f"transition impossible depuis le statut '{recommendation.statut}'"
        )
    if statut == "rejetee" and not motif:
        raise MissingMotif("Un motif est obligatoire pour rejeter.")

    old = recommendation.statut
    recommendation.statut = statut
    recommendation.valide_par = acteur.id
    session.add(
        Historique(
            entite="recommandation",
            identifiant=str(recommendation.id),
            ancienne_valeur=old,
            nouvelle_valeur=f"{statut};motif={motif}" if motif else statut,
            utilisateur_id=acteur.id,
        )
    )
    session.flush()
    return recommendation
