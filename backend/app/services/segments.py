"""Read services for routes, segments (GeoJSON) and the segment sheet (Prompt 05).

All list reads use a single query with `ST_AsGeoJSON` (no N+1) and reuse the
existing speed, classification and legend helpers. Nothing here computes a Star
Rating: the stars are imported rows only (CR-02).
"""

import csv
import io
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Etoiles,
    Intervention,
    Recommandation,
    Risque,
    Route,
    Segment,
    SegmentAttribut,
    Signalement,
    SourceDonnee,
)
from app.services.csv_utils import neutralise_cell
from app.services.legend import classify_layer
from app.services.risk import load_parameters
from app.services.segmentation import pk_label
from app.services.speed import retained_speed

# Table 1 of the report: the 8 itineraries grouped under the 6 axes.
AXE_ITINERAIRES = {
    "RN1": 2,  # Hassi Amor + Gabès–Médenine
    "RN19": 1,
    "RL941": 1,
    "RR108": 1,
    "RR117": 2,  # El May + côté Zarzis
    "RR118": 1,
}

# Safety attributes exposed by the segment sheet (CR-13 vocabulary).
ATTRIBUTE_FIELDS = (
    "obstacle_lateral_lt5m",
    "courbe_vitesse_gt80",
    "accotement_non_revetu",
    "glissiere_queue_de_carpe",
    "carrefour_T_tag_droite",
    "traversee_pieton_m",
    "pieton_sans_trottoir_gt40",
    "zone_urbaine_etroite",
    "marquage_degrade",
    "passage_pieton_non_eclaire",
    "route_3_voies_illisible",
    "densite_accidents_fsi_km_an",
    "risque_collectif",
)


def _source_dict(source: SourceDonnee | None) -> dict | None:
    """Serialise a source row, with the DEMO flag derived from its label (CR-09)."""
    if source is None:
        return None
    return {
        "nom": source.nom,
        "date": source.date.isoformat() if source.date else None,
        "version": source.version,
        "demo": source.nom.startswith("DEMO"),
    }


def list_routes(session: Session) -> list[dict]:
    """The six axes with itinerary count, length, segment count and source."""
    aggregates = {
        code: (int(count), float(total or 0.0))
        for code, count, total in session.execute(
            select(
                Route.code,
                func.count(Segment.id),
                func.coalesce(func.sum(Segment.longueur), 0.0),
            )
            .join(Segment, Segment.route_id == Route.id, isouter=True)
            .group_by(Route.code)
        ).all()
    }
    sources = {source.id: source for source in session.scalars(select(SourceDonnee))}

    items: list[dict] = []
    for route in session.scalars(select(Route).order_by(Route.code)):
        count, total = aggregates.get(route.code, (0, 0.0))
        items.append(
            {
                "id": route.id,
                "code": route.code,
                "nom": route.nom,
                "classe": route.classe,
                "description": route.description,
                "nb_itineraires": AXE_ITINERAIRES.get(route.code, 1),
                "nb_segments": count,
                "longueur_totale_m": round(total, 1),
                "source": _source_dict(sources.get(route.source_id)),
            }
        )
    return items


def _latest_risk_subquery():
    """One current `risque` row per segment (PostgreSQL DISTINCT ON)."""
    return (
        select(
            Risque.segment_id,
            Risque.score,
            Risque.version_formule,
        )
        .distinct(Risque.segment_id)
        .order_by(Risque.segment_id, Risque.date.desc(), Risque.id.desc())
        .subquery()
    )


def _stars_subquery():
    """Imported `avant` occupant stars per segment (read only, CR-02)."""
    return (
        select(Etoiles.segment_id, Etoiles.nombre_etoiles)
        .where(Etoiles.usager == "occupant", Etoiles.periode == "avant")
        .subquery()
    )


def _report_count_subquery():
    """Number of citizen reports per segment (CA-09 layer)."""
    return (
        select(Signalement.segment_id, func.count().label("nb"))
        .group_by(Signalement.segment_id)
        .subquery()
    )


def _intervention_count_subquery():
    """Number of interventions per segment (CA-09 layer)."""
    return (
        select(Recommandation.segment_id, func.count(Intervention.id).label("nb"))
        .join(Intervention, Intervention.recommandation_id == Recommandation.id)
        .group_by(Recommandation.segment_id)
        .subquery()
    )


def _layer_value(layer: str, row) -> object:
    """Raw value of the requested layer for one joined row."""
    if layer == "etoiles_occupant":
        return row.nombre_etoiles
    if layer == "densite_risque":
        return row.densite_accidents_fsi_km_an
    if layer == "risque_collectif":
        return row.risque_collectif
    if layer == "vitesse_v85":
        return retained_speed(row.vitesse_limite, row.vitesse_v85)
    if layer == "signalements":
        count = int(row.nb_signalements or 0)
        return count if count > 0 else None
    if layer == "interventions":
        count = int(row.nb_interventions or 0)
        return count if count > 0 else None
    return row.score  # score_risque


def list_segments(
    session: Session,
    route_code: str | None = None,
    layer: str = "score_risque",
    classe: int | None = None,
    bbox: tuple[float, float, float, float] | None = None,
    limit: int = 2000,
    offset: int = 0,
) -> dict:
    """A GeoJSON FeatureCollection of segments for one layer.

    One SQL query (ST_AsGeoJSON) and no per-row query. `classe` filters on the
    selected layer's class index (1..5); segments without a value are exposed as
    `non_calcule` for the score layer (Prompt 05).
    """
    params = load_parameters(session)
    stars = _stars_subquery()
    latest_risk = _latest_risk_subquery()
    report_counts = _report_count_subquery()
    intervention_counts = _intervention_count_subquery()

    statement = (
        select(
            Segment.id.label("segment_id"),
            Segment.code.label("code"),
            Route.code.label("route_code"),
            Segment.pk_debut,
            Segment.pk_fin,
            Segment.longueur,
            Segment.vitesse_limite,
            Segment.vitesse_v85,
            Segment.segmente_100m,
            SourceDonnee.nom.label("source_nom"),
            SourceDonnee.date.label("source_date"),
            SourceDonnee.version.label("source_version"),
            SegmentAttribut.densite_accidents_fsi_km_an,
            SegmentAttribut.risque_collectif,
            stars.c.nombre_etoiles,
            latest_risk.c.score,
            func.coalesce(report_counts.c.nb, 0).label("nb_signalements"),
            func.coalesce(intervention_counts.c.nb, 0).label("nb_interventions"),
            func.ST_AsGeoJSON(Segment.geometrie).label("geojson"),
        )
        .join(Route, Route.id == Segment.route_id)
        .join(SourceDonnee, SourceDonnee.id == Segment.source_id)
        .outerjoin(SegmentAttribut, SegmentAttribut.segment_id == Segment.id)
        .outerjoin(stars, stars.c.segment_id == Segment.id)
        .outerjoin(latest_risk, latest_risk.c.segment_id == Segment.id)
        .outerjoin(report_counts, report_counts.c.segment_id == Segment.id)
        .outerjoin(
            intervention_counts, intervention_counts.c.segment_id == Segment.id
        )
        .order_by(Segment.id)
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if bbox is not None:
        statement = statement.where(
            func.ST_Intersects(
                Segment.geometrie,
                func.ST_MakeEnvelope(bbox[0], bbox[1], bbox[2], bbox[3], 4326),
            )
        )

    features: list[dict] = []
    for row in session.execute(statement):
        value = _layer_value(layer, row)
        classified = classify_layer(layer, value, params)
        if classe is not None and classified["classe"] != classe:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(row.geojson),
                "properties": {
                    "id": row.segment_id,
                    "route_code": row.route_code,
                    "pk_debut": pk_label(row.pk_debut),
                    "pk_fin": pk_label(row.pk_fin),
                    "longueur_m": row.longueur,
                    "vitesse_limite": row.vitesse_limite,
                    "v85": row.vitesse_v85,
                    "vitesse_retenue": retained_speed(row.vitesse_limite, row.vitesse_v85),
                    "segmente_100m": row.segmente_100m,
                    "value": value,
                    "classe": classified["classe"],
                    "classe_label": classified["classe_label"],
                    "color": classified["color"],
                    "source": {
                        "nom": row.source_nom,
                        "date": row.source_date.isoformat() if row.source_date else None,
                        "version": row.source_version,
                        "demo": row.source_nom.startswith("DEMO"),
                    },
                },
            }
        )

    paginated = features[offset : offset + limit]
    return {"type": "FeatureCollection", "features": paginated}


def export_csv(
    session: Session,
    route_code: str | None = None,
    layer: str = "score_risque",
    classe: int | None = None,
    bbox: tuple[float, float, float, float] | None = None,
) -> str:
    """The segment view as CSV (CA-11), with injection-safe cells."""
    collection = list_segments(
        session,
        route_code=route_code,
        layer=layer,
        classe=classe,
        bbox=bbox,
        limit=2000,
        offset=0,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "ID",
            "Route",
            "PK début",
            "PK fin",
            "Longueur (m)",
            "Vitesse limite",
            "V85",
            "Vitesse retenue",
            "Segmenté à 100 m",
            "Valeur",
            "Classe",
            "Classe (libellé)",
            "Couleur",
            "Source",
        ]
    )
    for feature in collection["features"]:
        props = feature["properties"]
        source = props.get("source") or {}
        writer.writerow(
            [
                neutralise_cell(props["id"]),
                neutralise_cell(props["route_code"]),
                neutralise_cell(props["pk_debut"]),
                neutralise_cell(props["pk_fin"]),
                neutralise_cell(props["longueur_m"]),
                neutralise_cell(props["vitesse_limite"]),
                neutralise_cell(props["v85"]),
                neutralise_cell(props["vitesse_retenue"]),
                neutralise_cell(props["segmente_100m"]),
                neutralise_cell(props["value"]),
                neutralise_cell(props["classe"]),
                neutralise_cell(props["classe_label"]),
                neutralise_cell(props["color"]),
                neutralise_cell(source.get("nom")),
            ]
        )
    return buffer.getvalue()


def _latest_risk(session: Session, segment_id: int) -> Risque | None:
    return session.scalars(
        select(Risque)
        .where(Risque.segment_id == segment_id)
        .order_by(Risque.date.desc(), Risque.id.desc())
        .limit(1)
    ).first()


def get_segment_detail(
    session: Session, segment_id: int, include_score: bool
) -> dict | None:
    """Full segment sheet. `include_score` is False for citizens (no number)."""
    found = session.execute(
        select(Segment, Route.code, SourceDonnee)
        .join(Route, Route.id == Segment.route_id)
        .join(SourceDonnee, SourceDonnee.id == Segment.source_id)
        .where(Segment.id == segment_id)
    ).first()
    if found is None:
        return None
    segment, route_code, segment_source = found

    lon, lat = session.execute(
        select(
            func.ST_X(func.ST_Centroid(Segment.geometrie)),
            func.ST_Y(func.ST_Centroid(Segment.geometrie)),
        ).where(Segment.id == segment_id)
    ).one()

    attribute_row = session.execute(
        select(SegmentAttribut, SourceDonnee)
        .join(SourceDonnee, SourceDonnee.id == SegmentAttribut.source_id)
        .where(SegmentAttribut.segment_id == segment_id)
    ).first()

    attributs = None
    sources: dict[int, SourceDonnee] = {segment_source.id: segment_source}
    if attribute_row is not None:
        attribute, attribute_source = attribute_row
        sources[attribute_source.id] = attribute_source
        attributs = {field: getattr(attribute, field) for field in ATTRIBUTE_FIELDS}
        attributs["source"] = _source_dict(attribute_source)

    star_rows = session.execute(
        select(Etoiles, SourceDonnee)
        .join(SourceDonnee, SourceDonnee.id == Etoiles.source_id)
        .where(Etoiles.segment_id == segment_id)
        .order_by(Etoiles.usager, Etoiles.periode)
    ).all()
    stars: list[dict] = []
    for star, star_source in star_rows:
        sources[star_source.id] = star_source
        stars.append(
            {
                "usager": star.usager,
                "periode": star.periode,
                "nombre_etoiles": star.nombre_etoiles,
                "source": star.source,
                "date_codage": star.date_codage.isoformat() if star.date_codage else None,
                "source_donnee": _source_dict(star_source),
            }
        )

    risk = _latest_risk(session, segment_id)
    if risk is None:
        score = {"classe": "non_calcule", "classe_label": "non calculé", "color": None}
    else:
        detail = risk.detail_facteurs or {}
        score = {
            "classe": risk.classe,
            "classe_label": detail.get("classe_label", ""),
            "color": detail.get("color", ""),
        }
        if include_score:
            score["valeur"] = int(risk.score)
            score["lien"] = f"/risk/segments/{segment_id}"
            score["version_formule"] = risk.version_formule

    return {
        "id": segment.id,
        "code": segment.code,
        "route": route_code,
        "pk_debut": pk_label(segment.pk_debut),
        "pk_fin": pk_label(segment.pk_fin),
        "longueur_m": segment.longueur,
        "vitesse_limite": segment.vitesse_limite,
        "v85": segment.vitesse_v85,
        "vitesse_retenue": retained_speed(segment.vitesse_limite, segment.vitesse_v85),
        "segmente_100m": segment.segmente_100m,
        "centroid": {"lon": float(lon), "lat": float(lat)},
        "stars": stars,
        "attributs": attributs,
        "sources": [_source_dict(source) for source in sources.values()],
        "donnees_demo": segment_source.nom.startswith("DEMO"),
        "score": score,
    }


def parse_bbox(raw: str) -> tuple[float, float, float, float]:
    """Parse `minx,miny,maxx,maxy` into four floats, else raise ValueError."""
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 4:
        raise ValueError("bbox doit contenir quatre nombres : minx,miny,maxx,maxy")
    try:
        minx, miny, maxx, maxy = (float(part) for part in parts)
    except ValueError as error:
        raise ValueError("bbox doit contenir quatre nombres : minx,miny,maxx,maxy") from error
    if maxx <= minx or maxy <= miny:
        raise ValueError("bbox invalide : max doit être supérieur à min")
    return minx, miny, maxx, maxy
