"""Dashboard KPIs and charts (Module 5, Prompt 07, TB-01..TB-08).

All aggregations are SQL (or one bulk query) with no per-row query. Stars are
only read from the imports (CR-02); the five classes and their colours come from
the classification service (CR-04); the source of every dataset is returned
(CR-09).
"""

from collections import defaultdict
from datetime import date, datetime, time, timezone

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    Etoiles,
    Intervention,
    Recommandation,
    Risque,
    Route,
    Segment,
    Signalement,
    SourceDonnee,
)
from app.services.classification import CLASSES
from app.services.interventions import STATUT_LABELS, STATUTS
from app.services.report_categories import CATEGORIES
from app.services.risk_score import MENTION

REPORT_STATUSES = ("en_attente", "valide", "rejete", "en_cours", "resolu")
VALIDATED_REPORT_STATUSES = ("valide", "en_cours", "resolu")


class DashboardError(Exception):
    """Base class of the dashboard errors."""


class InvalidFilter(DashboardError):
    """The requested status filter is neither a report nor an intervention status."""


def weighted_share_3plus(pairs: list[tuple[float, int]]) -> float | None:
    """Length-weighted percentage of segments rated 3 stars or more.

    `pairs` contains `(length, stars)` for one route and one period. Returns a
    percentage rounded to one decimal, or None when there is no length.
    """
    total = sum(length for length, _ in pairs)
    if total <= 0:
        return None
    good = sum(length for length, stars in pairs if stars >= 3)
    return round(100.0 * good / total, 1)


def _source_payload(source: SourceDonnee | None) -> dict | None:
    if source is None:
        return None
    return {
        "nom": source.nom,
        "date": source.date,
        "version": source.version,
        "demo": source.nom.startswith("DEMO"),
    }


def _day_bounds(date_from: date | None, date_to: date | None):
    low = (
        datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        if date_from is not None
        else None
    )
    high = (
        datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        if date_to is not None
        else None
    )
    return low, high


def build_kpis(
    session: Session,
    route_code: str | None = None,
    statut: str | None = None,
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict:
    """Build every dashboard indicator, chart and source in one response."""
    report_status = statut if statut in REPORT_STATUSES else None
    intervention_status = statut if statut in STATUTS else None
    if statut is not None and report_status is None and intervention_status is None:
        raise InvalidFilter(f"Statut inconnu : {statut}.")
    low, high = _day_bounds(date_from, date_to)

    # --- Segments (route filter only: reference data, not date-filtered) ---
    segments_statement = (
        select(func.count(distinct(Risque.segment_id)))
        .select_from(Risque)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
    )
    if route_code is not None:
        segments_statement = segments_statement.where(Route.code == route_code)
    segments_analyses = session.scalar(segments_statement) or 0
    segments_high_risk = session.scalar(
        segments_statement.where(Risque.classe.in_(("rouge", "noir")))
    ) or 0

    class_statement = (
        select(Risque.classe, func.count(distinct(Risque.segment_id)))
        .select_from(Risque)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
    )
    if route_code is not None:
        class_statement = class_statement.where(Route.code == route_code)
    class_counts = dict(
        session.execute(class_statement.group_by(Risque.classe)).all()
    )
    segments_par_classe = [
        {
            "classe_index": index,
            "classe": meta["key"],
            "label": meta["label"],
            "color": meta["color"],
            "count": class_counts.get(meta["key"], 0),
        }
        for index, meta in enumerate(CLASSES, start=1)
    ]

    # --- Reports ---
    def report_statement():
        statement = select(func.count(distinct(Signalement.id))).select_from(Signalement)
        if route_code is not None:
            statement = statement.join(
                Segment, Segment.id == Signalement.segment_id
            ).join(Route, Route.id == Segment.route_id).where(Route.code == route_code)
        if report_status is not None:
            statement = statement.where(Signalement.statut == report_status)
        if low is not None:
            statement = statement.where(Signalement.created_at >= low)
        if high is not None:
            statement = statement.where(Signalement.created_at <= high)
        return statement

    signalements_recus = session.scalar(report_statement()) or 0
    signalements_valides = session.scalar(
        report_statement().where(Signalement.statut.in_(VALIDATED_REPORT_STATUSES))
    ) or 0

    category_statement = select(
        Signalement.categorie, func.count(distinct(Signalement.id))
    ).select_from(Signalement)
    if route_code is not None:
        category_statement = category_statement.join(
            Segment, Segment.id == Signalement.segment_id
        ).join(Route, Route.id == Segment.route_id).where(Route.code == route_code)
    if report_status is not None:
        category_statement = category_statement.where(
            Signalement.statut == report_status
        )
    if low is not None:
        category_statement = category_statement.where(Signalement.created_at >= low)
    if high is not None:
        category_statement = category_statement.where(Signalement.created_at <= high)
    category_counts = dict(
        session.execute(category_statement.group_by(Signalement.categorie)).all()
    )
    signalements_par_categorie = [
        {
            "categorie": category["key"],
            "label": category["label"],
            "count": category_counts.get(category["key"], 0),
        }
        for category in CATEGORIES
    ]

    # --- Interventions ---
    intervention_statement = (
        select(Intervention.statut, func.count(distinct(Intervention.id)))
        .select_from(Intervention)
        .join(Recommandation, Recommandation.id == Intervention.recommandation_id)
        .join(Segment, Segment.id == Recommandation.segment_id)
        .join(Route, Route.id == Segment.route_id)
    )
    if route_code is not None:
        intervention_statement = intervention_statement.where(Route.code == route_code)
    if intervention_status is not None:
        intervention_statement = intervention_statement.where(
            Intervention.statut == intervention_status
        )
    if responsable_id is not None:
        intervention_statement = intervention_statement.where(
            Intervention.responsable_id == responsable_id
        )
    if low is not None:
        intervention_statement = intervention_statement.where(
            Intervention.created_at >= low
        )
    if high is not None:
        intervention_statement = intervention_statement.where(
            Intervention.created_at <= high
        )
    intervention_counts = dict(
        session.execute(
            intervention_statement.group_by(Intervention.statut)
        ).all()
    )
    interventions_par_statut = {
        status: intervention_counts.get(status, 0) for status in STATUTS
    }
    interventions_total = sum(interventions_par_statut.values())

    # --- Stars share (TB-06): read-only, length-weighted, per route ---
    star_source = session.scalars(
        select(SourceDonnee)
        .join(Etoiles, Etoiles.source_id == SourceDonnee.id)
        .limit(1)
    ).first()
    star_statement = (
        select(
            Route.code,
            Etoiles.periode,
            Segment.longueur,
            Etoiles.nombre_etoiles,
        )
        .select_from(Etoiles)
        .join(Segment, Segment.id == Etoiles.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .where(Etoiles.usager == "occupant")
    )
    if route_code is not None:
        star_statement = star_statement.where(Route.code == route_code)
    groups: dict[str, dict[str, list[tuple[float, int]]]] = defaultdict(
        lambda: {"avant": [], "apres": []}
    )
    for route, periode, length, stars in session.execute(star_statement):
        if periode in ("avant", "apres"):
            groups[route][periode].append((float(length), int(stars)))
    etoiles_par_route = [
        {
            "route": route,
            "avant_pct": weighted_share_3plus(groups[route]["avant"]),
            "apres_pct": weighted_share_3plus(groups[route]["apres"]),
            "unite": "% de km à 3 étoiles ou plus",
            "source": _source_payload(star_source),
        }
        for route in (
            [route_code] if route_code is not None else sorted(groups)
        )
        if route in groups
    ]

    sources = [
        _source_payload(source)
        for source in session.scalars(select(SourceDonnee).order_by(SourceDonnee.nom))
    ]

    return {
        "indicateurs": {
            "segments_analyses": segments_analyses,
            "segments_risque_eleve": segments_high_risk,
            "signalements_recus": signalements_recus,
            "signalements_valides_ou_resolus": signalements_valides,
            "interventions_par_statut": interventions_par_statut,
            "interventions_total": interventions_total,
        },
        "etoiles_par_route": etoiles_par_route,
        "graphiques": {
            "segments_par_classe": segments_par_classe,
            "signalements_par_categorie": signalements_par_categorie,
            "interventions_par_statut": [
                {
                    "statut": status,
                    "statut_label": STATUT_LABELS[status],
                    "count": interventions_par_statut[status],
                }
                for status in STATUTS
            ],
        },
        "mention": MENTION,
        "sources": sources,
    }
