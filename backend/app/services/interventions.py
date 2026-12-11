"""Intervention tracking (Module 5, Prompt 07).

An intervention exists only to carry out a human-validated recommendation
(CR-11). Status moves strictly `a_planifier -> planifiee -> en_cours -> terminee`.
Finishing an intervention never changes a star or an iRAP attribute (CR-02); the
response only suggests a new VIDA recodification.
"""

import csv
import io
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ContreMesure,
    Etoiles,
    Historique,
    Intervention,
    Recommandation,
    Risque,
    Route,
    Segment,
    Utilisateur,
)
from app.models.enums import PRIORITES_INTERVENTION, STATUTS_INTERVENTION, USAGERS
from app.services.recommandations import recommendation_cost
from app.services.risk_score import MENTION

PRIORITES = PRIORITES_INTERVENTION
STATUTS = STATUTS_INTERVENTION

PRIORITE_LABELS = {
    "haute": "Haute",
    "moyenne": "Moyenne",
    "basse": "Basse",
}

STATUT_LABELS = {
    "a_planifier": "À planifier",
    "planifiee": "Planifiée",
    "en_cours": "En cours",
    "terminee": "Terminée",
}

# The only legal next status. `terminee` is terminal.
NEXT_STATUS = {
    "a_planifier": "planifiee",
    "planifiee": "en_cours",
    "en_cours": "terminee",
    "terminee": None,
}

# Statuses that keep a recommendation "busy": one active intervention at most.
ACTIVE_STATUSES = ("a_planifier", "planifiee", "en_cours")

CLASS_INDEX = {"vert": 1, "jaune": 2, "orange": 3, "rouge": 4, "noir": 5}


class InterventionError(Exception):
    """Base class of the intervention errors mapped to HTTP codes."""


class InterventionNotFound(InterventionError):
    pass


class RecommendationNotFound(InterventionError):
    pass


class NotResponsable(PermissionError):
    """Only a `responsable` may create or modify an intervention (CR-11)."""


class RecommendationNotValidated(InterventionError):
    pass


class ActiveInterventionExists(InterventionError):
    pass


class InvalidPriorite(InterventionError):
    pass


class InvalidResponsable(InterventionError):
    pass


class InvalidCost(InterventionError):
    pass


class InvalidStatus(InterventionError):
    pass


class InvalidTransition(InterventionError):
    pass


def utcnow() -> datetime:
    """Current UTC time. Tests may freeze it."""
    return datetime.now(timezone.utc)


def _journal(
    session: Session,
    intervention_id: int,
    old: str | None,
    new: str,
    utilisateur_id: int | None,
) -> None:
    session.add(
        Historique(
            entite="intervention",
            identifiant=str(intervention_id),
            ancienne_valeur=old,
            nouvelle_valeur=new,
            utilisateur_id=utilisateur_id,
        )
    )


def _base_query():
    """Interventions with their recommendation, segment, route, countermeasure and owner."""
    return (
        select(
            Intervention,
            Recommandation,
            Segment,
            Route,
            ContreMesure,
            Utilisateur,
        )
        .join(Recommandation, Recommandation.id == Intervention.recommandation_id)
        .join(Segment, Segment.id == Recommandation.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .outerjoin(ContreMesure, ContreMesure.id == Recommandation.contre_mesure_id)
        .outerjoin(Utilisateur, Utilisateur.id == Intervention.responsable_id)
    )


def _item(
    intervention: Intervention,
    recommendation: Recommandation,
    segment: Segment,
    route: Route,
    contre_mesure: ContreMesure | None,
    responsable: Utilisateur | None,
) -> dict:
    return {
        "id": intervention.id,
        "recommandation_id": intervention.recommandation_id,
        "titre": intervention.titre,
        "segment_id": segment.id,
        "segment_code": segment.code,
        "route": route.code,
        "danger": {
            "regle": recommendation.regle,
            "justification": recommendation.justification,
        },
        "contre_mesure": (
            {
                "id_irap": contre_mesure.id_irap,
                "libelle": contre_mesure.libelle,
                "unite": contre_mesure.unite,
            }
            if contre_mesure is not None
            else None
        ),
        "priorite": intervention.priorite,
        "priorite_label": PRIORITE_LABELS.get(intervention.priorite),
        "cout_estime": (
            float(intervention.cout_estime)
            if intervention.cout_estime is not None
            else None
        ),
        "responsable": (
            {
                "id": responsable.id,
                "nom": responsable.nom,
                "email": responsable.email,
            }
            if responsable is not None
            else None
        ),
        "statut": intervention.statut,
        "statut_label": STATUT_LABELS.get(intervention.statut),
        "score_avant": intervention.score_avant,
        "date_debut": intervention.date_debut,
        "date_cloture": intervention.date_cloture,
        "recodification_recommandee": intervention.statut == "terminee",
        "created_at": intervention.created_at,
        "updated_at": intervention.updated_at,
    }


def _latest_risk(session: Session, segment_id: int) -> Risque | None:
    return session.scalars(
        select(Risque)
        .where(Risque.segment_id == segment_id)
        .order_by(Risque.date.desc(), Risque.id.desc())
        .limit(1)
    ).first()


def _class_index(session: Session, segment_id: int) -> int | None:
    risk = _latest_risk(session, segment_id)
    if risk is None:
        return None
    detail = risk.detail_facteurs or {}
    if detail.get("classe_index") is not None:
        return int(detail["classe_index"])
    return CLASS_INDEX.get(risk.classe)


def _default_priorite(class_index: int | None) -> str:
    """Classes 4–5 -> haute, class 3 -> moyenne, otherwise basse."""
    if class_index in (4, 5):
        return "haute"
    if class_index == 3:
        return "moyenne"
    return "basse"


def _validate_priorite(priorite: str) -> None:
    if priorite not in PRIORITES:
        raise InvalidPriorite(f"Priorité inconnue : {priorite}.")


def _validate_responsable(session: Session, responsable_id: int) -> Utilisateur:
    user = session.get(Utilisateur, responsable_id)
    if user is None or not user.actif or user.role != "responsable":
        raise InvalidResponsable(
            "Le responsable doit être un utilisateur actif avec le rôle responsable."
        )
    return user


def _validate_cost(cout_estime: float) -> Decimal:
    if float(cout_estime) < 0:
        raise InvalidCost("Le coût estimé ne peut pas être négatif.")
    return Decimal(str(cout_estime))


def create_intervention(
    session: Session,
    recommandation_id: int,
    acteur: Utilisateur | None,
    priorite: str | None = None,
    cout_estime: float | None = None,
    responsable_id: int | None = None,
    now: datetime | None = None,
) -> dict:
    """Create an intervention from a validated recommendation (CR-11, TB-04).

    Defaults: cost from the recommendation estimate, priority from the segment's
    risk class, and `score_avant` from the current score. One active intervention
    per recommendation.
    """
    if acteur is None or acteur.role != "responsable":
        raise NotResponsable("Seul un responsable peut créer une intervention (CR-11).")

    recommendation = session.get(Recommandation, recommandation_id)
    if recommendation is None:
        raise RecommendationNotFound(f"Recommandation {recommandation_id} introuvable.")
    if recommendation.statut != "validee":
        raise RecommendationNotValidated(
            "Une intervention ne peut être créée que depuis une recommandation validée."
        )

    active = session.scalar(
        select(Intervention.id).where(
            Intervention.recommandation_id == recommandation_id,
            Intervention.statut.in_(ACTIVE_STATUSES),
        )
    )
    if active is not None:
        raise ActiveInterventionExists(
            "Cette recommandation a déjà une intervention active."
        )

    if priorite is None:
        priorite = _default_priorite(_class_index(session, recommendation.segment_id))
    else:
        _validate_priorite(priorite)

    if cout_estime is None:
        estimate = recommendation_cost(session, recommendation)
        cost = Decimal(str(estimate)) if estimate is not None else None
    else:
        cost = _validate_cost(cout_estime)

    if responsable_id is not None:
        _validate_responsable(session, responsable_id)

    risk = _latest_risk(session, recommendation.segment_id)
    now = now or utcnow()
    intervention = Intervention(
        recommandation_id=recommendation.id,
        priorite=priorite,
        cout_estime=cost,
        responsable_id=responsable_id,
        statut="a_planifier",
        score_avant=risk.score if risk is not None else None,
        created_at=now,
        updated_at=now,
    )
    session.add(intervention)
    session.flush()
    _journal(
        session,
        intervention.id,
        None,
        f"creation;recommandation={recommendation.id};statut=a_planifier",
        acteur.id,
    )
    session.flush()
    return get_intervention(session, intervention.id) or {}


def update_intervention(
    session: Session,
    intervention_id: int,
    acteur: Utilisateur | None,
    priorite: str | None = None,
    cout_estime: float | None = None,
    responsable_id: int | None = None,
    statut: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Edit an intervention and move it to the next status (TB-03, TB-04, TB-05)."""
    if acteur is None or acteur.role != "responsable":
        raise NotResponsable("Seul un responsable peut modifier une intervention (CR-11).")

    intervention = session.get(Intervention, intervention_id)
    if intervention is None:
        raise InterventionNotFound(f"Intervention {intervention_id} introuvable.")

    now = now or utcnow()
    changes: list[tuple[str, str | None, str]] = []

    if priorite is not None and priorite != intervention.priorite:
        _validate_priorite(priorite)
        changes.append(("priorite", intervention.priorite, priorite))
        intervention.priorite = priorite

    if cout_estime is not None:
        new_cost = _validate_cost(cout_estime)
        if new_cost != intervention.cout_estime:
            old_cost = (
                str(intervention.cout_estime)
                if intervention.cout_estime is not None
                else None
            )
            changes.append(("cout_estime", old_cost, str(new_cost)))
            intervention.cout_estime = new_cost

    if responsable_id is not None and responsable_id != intervention.responsable_id:
        _validate_responsable(session, responsable_id)
        old_responsable = (
            str(intervention.responsable_id)
            if intervention.responsable_id is not None
            else None
        )
        changes.append(("responsable_id", old_responsable, str(responsable_id)))
        intervention.responsable_id = responsable_id

    if statut is not None:
        if statut not in STATUTS:
            raise InvalidStatus(f"Statut inconnu : {statut}.")
        expected = NEXT_STATUS[intervention.statut]
        if statut != expected:
            raise InvalidTransition(
                f"Transition impossible de '{intervention.statut}' vers '{statut}'."
            )
        old_status = intervention.statut
        intervention.statut = statut
        if statut == "en_cours":
            intervention.date_debut = now.date()
        if statut == "terminee":
            intervention.date_cloture = now
        changes.append(("statut", old_status, statut))

    if changes:
        intervention.updated_at = now
        for field, old, new in changes:
            _journal(
                session,
                intervention.id,
                f"{field}={old}" if old is not None else None,
                f"{field}={new}",
                acteur.id,
            )
        session.flush()

    return get_intervention(session, intervention.id) or {}


def get_intervention(session: Session, intervention_id: int) -> dict | None:
    """Full intervention detail with joined tracking data, or None."""
    row = session.execute(
        _base_query().where(Intervention.id == intervention_id)
    ).first()
    if row is None:
        return None
    return _item(*row)


def list_interventions(
    session: Session,
    route_code: str | None = None,
    statut: str | None = None,
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Paginated tracking table with the TB-08 filters."""
    statement = _base_query()
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if statut is not None:
        statement = statement.where(Intervention.statut == statut)
    if responsable_id is not None:
        statement = statement.where(Intervention.responsable_id == responsable_id)
    if date_from is not None:
        statement = statement.where(
            Intervention.created_at
            >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        )
    if date_to is not None:
        statement = statement.where(
            Intervention.created_at
            <= datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        )
    statement = statement.order_by(
        Intervention.created_at.desc(), Intervention.id.desc()
    )

    items = [_item(*row) for row in session.execute(statement)]
    return items[offset : offset + limit], len(items)


def get_history(session: Session, intervention_id: int) -> list[dict] | None:
    """The history rows of one intervention, oldest first (TB-05)."""
    if session.get(Intervention, intervention_id) is None:
        return None
    rows = session.execute(
        select(Historique, Utilisateur.nom)
        .outerjoin(Utilisateur, Utilisateur.id == Historique.utilisateur_id)
        .where(
            Historique.entite == "intervention",
            Historique.identifiant == str(intervention_id),
        )
        .order_by(Historique.id)
    ).all()
    return [
        {
            "id": entry.id,
            "ancienne_valeur": entry.ancienne_valeur,
            "nouvelle_valeur": entry.nouvelle_valeur,
            "utilisateur_id": entry.utilisateur_id,
            "utilisateur_nom": nom,
            "date": entry.date,
        }
        for entry, nom in rows
    ]


def get_avant_apres(session: Session, intervention_id: int) -> dict | None:
    """Imported stars before/after plus the score snapshot (TB-09, optional)."""
    row = session.execute(
        _base_query().where(Intervention.id == intervention_id)
    ).first()
    if row is None:
        return None
    intervention, _recommendation, segment, route, _cm, _responsable = row

    by_usager: dict[str, dict] = {
        usager: {"avant": None, "apres": None} for usager in USAGERS
    }
    stars = session.scalars(
        select(Etoiles)
        .where(Etoiles.segment_id == segment.id)
        .order_by(Etoiles.usager, Etoiles.periode)
    ).all()
    for star in stars:
        if star.usager not in by_usager or star.periode not in ("avant", "apres"):
            continue
        by_usager[star.usager][star.periode] = {
            "nombre_etoiles": star.nombre_etoiles,
            "source": star.source,
            "date_codage": star.date_codage,
        }

    current = _latest_risk(session, segment.id)
    return {
        "intervention_id": intervention.id,
        "segment_id": segment.id,
        "segment_code": segment.code,
        "route": route.code,
        "stars": [
            {"usager": usager, **by_usager[usager]} for usager in USAGERS
        ],
        "score_avant": intervention.score_avant,
        "score_actuel": current.score if current is not None else None,
        "mention": MENTION,
        "note": (
            "Étoiles importées de VIDA (CR-02) ; le score est un indicateur "
            "d'aide à la décision (CR-03)."
        ),
    }


def neutralise_cell(value: object) -> str:
    """Neutralise a CSV-injection cell by prefixing =, +, - or @ with a quote."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


def export_csv(
    session: Session,
    route_code: str | None = None,
    statut: str | None = None,
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> str:
    """The tracking table as CSV, with injection-safe cells (TB-10, optional)."""
    items, _total = list_interventions(
        session,
        route_code=route_code,
        statut=statut,
        responsable_id=responsable_id,
        date_from=date_from,
        date_to=date_to,
        limit=100_000,
        offset=0,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "Segment",
            "Route",
            "Règle",
            "Justification",
            "Contre-mesure (ID)",
            "Contre-mesure",
            "Priorité",
            "Coût estimé (DT)",
            "Responsable",
            "Statut",
            "Créée le",
            "Clôturée le",
        ]
    )
    for item in items:
        countermeasure = item["contre_mesure"] or {}
        responsible = item["responsable"] or {}
        writer.writerow(
            [
                neutralise_cell(item["segment_code"]),
                neutralise_cell(item["route"]),
                neutralise_cell(item["danger"]["regle"]),
                neutralise_cell(item["danger"]["justification"]),
                neutralise_cell(countermeasure.get("id_irap")),
                neutralise_cell(countermeasure.get("libelle")),
                neutralise_cell(item["priorite_label"]),
                neutralise_cell(item["cout_estime"]),
                neutralise_cell(responsible.get("nom")),
                neutralise_cell(item["statut_label"]),
                neutralise_cell(item["created_at"]),
                neutralise_cell(item["date_cloture"]),
            ]
        )
    return buffer.getvalue()
