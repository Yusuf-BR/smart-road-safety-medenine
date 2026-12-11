"""Segment import (Prompt 05, Part 4).

Accepts a CSV or GeoJSON upload plus the required source metadata. Each row is
validated on its own: a bad row is rejected with its line number and reason while
the valid rows are inserted. The import is an upsert on the stable segment code.

It never touches `etoiles` or `segment_attribut` (CR-02, CR-14): a segment import
adds geometry and speeds only.
"""

import csv
import io
import json
from datetime import date

from shapely import wkt as shapely_wkt
from shapely.geometry import LineString
from shapely.geometry import shape as shapely_shape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Historique, Route, Segment, SourceDonnee
from app.services.segmentation import haversine_m

MAX_IMPORT_BYTES = 5 * 1024 * 1024

# Rough bounding box of the Médenine governorate (WGS84, lon/lat).
MEDENINE_BBOX = (9.8, 32.4, 11.7, 34.2)


class ImportProblem(Exception):
    """Base class of an import error mapped to an HTTP status by the router."""


class TooLarge(ImportProblem):
    """The uploaded file exceeds the 5 MB limit."""


class InvalidImport(ImportProblem):
    """The file cannot be parsed or lacks required metadata/columns."""


def _inside_bbox(lon: float, lat: float) -> bool:
    minx, miny, maxx, maxy = MEDENINE_BBOX
    return minx <= lon <= maxx and miny <= lat <= maxy


def _ewkt(coords: list[tuple[float, float]]) -> str:
    body = ", ".join(f"{lon:.6f} {lat:.6f}" for lon, lat in coords)
    return f"SRID=4326;LINESTRING({body})"


def _length_m(coords: list[tuple[float, float]]) -> float:
    return sum(
        haversine_m(previous, current)
        for previous, current in zip(coords, coords[1:], strict=False)
    )


def _parse_csv(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise InvalidImport("fichier CSV vide.")
    fields = {name.strip() for name in reader.fieldnames if name}
    required = {"id", "route_code", "pk_debut", "pk_fin", "vitesse_limite"}
    missing = required - fields
    if missing:
        raise InvalidImport("colonnes manquantes : " + ", ".join(sorted(missing)))
    has_wkt = "wkt" in fields
    has_latlon = {"lat_debut", "lon_debut", "lat_fin", "lon_fin"} <= fields
    if not has_wkt and not has_latlon:
        raise InvalidImport(
            "colonne de géométrie manquante (wkt ou lat_debut/lon_debut/lat_fin/lon_fin)."
        )
    return [{"index": number, "data": row} for number, row in enumerate(reader, start=2)]


def _parse_geojson(text: str) -> list[dict]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise InvalidImport("GeoJSON invalide.") from error
    if data.get("type") == "FeatureCollection":
        features = data.get("features") or []
    elif data.get("type") == "Feature":
        features = [data]
    else:
        raise InvalidImport("GeoJSON doit être une FeatureCollection.")
    return [
        {
            "index": number,
            "data": feature.get("properties") or {},
            "geometry": feature.get("geometry"),
        }
        for number, feature in enumerate(features, start=1)
    ]


def _parse_entries(content: bytes, filename: str | None) -> list[dict]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise InvalidImport("le fichier doit être encodé en UTF-8.") from error

    name = (filename or "").lower()
    if name.endswith(".csv"):
        return _parse_csv(text)
    if name.endswith((".geojson", ".json")):
        return _parse_geojson(text)
    # Unknown extension: sniff the content.
    stripped = text.lstrip()
    if stripped.startswith(("{", "[")):
        return _parse_geojson(text)
    return _parse_csv(text)


def _geometry_from_entry(entry: dict) -> LineString:
    """Build and validate the LineString of a CSV or GeoJSON entry."""
    if entry.get("geometry") is not None:
        geometry = shapely_shape(entry["geometry"])
    else:
        row = entry["data"]
        raw_wkt = (row.get("wkt") or "").strip()
        if raw_wkt:
            geometry = shapely_wkt.loads(raw_wkt)
        else:
            try:
                lon_debut = float(row["lon_debut"])
                lat_debut = float(row["lat_debut"])
                lon_fin = float(row["lon_fin"])
                lat_fin = float(row["lat_fin"])
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError("coordonnées de début/fin invalides.") from error
            geometry = LineString([(lon_debut, lat_debut), (lon_fin, lat_fin)])

    if not isinstance(geometry, LineString):
        raise ValueError("la géométrie doit être une LineString.")
    if not geometry.is_valid:
        raise ValueError("la géométrie est invalide.")
    coords = list(geometry.coords)
    if len(coords) < 2:
        raise ValueError("la géométrie doit avoir au moins deux points.")
    for lon, lat in coords:
        if not _inside_bbox(lon, lat):
            raise ValueError("coordonnées hors des limites du gouvernorat de Médenine.")
    return geometry


def _validate_entry(entry: dict, route_ids: dict[str, int]) -> dict:
    """Return the segment field values of one entry, or raise ValueError."""
    row = entry["data"]
    code = (row.get("id") or "").strip()
    if not code:
        raise ValueError("id manquant.")
    route_code = (row.get("route_code") or "").strip()
    if route_code not in route_ids:
        raise ValueError(f"route inconnue : {route_code}.")
    try:
        pk_debut = int(str(row["pk_debut"]).strip())
        pk_fin = int(str(row["pk_fin"]).strip())
        vitesse_limite = int(str(row["vitesse_limite"]).strip())
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("valeurs numériques invalides (pk_debut, pk_fin, vitesse_limite).") from error
    if pk_fin <= pk_debut:
        raise ValueError("pk_fin doit être supérieur à pk_debut.")
    if vitesse_limite <= 0:
        raise ValueError("vitesse_limite doit être positive.")

    raw_v85 = row.get("v85")
    vitesse_v85 = None
    if raw_v85 is not None and str(raw_v85).strip():
        try:
            vitesse_v85 = int(str(raw_v85).strip())
        except ValueError as error:
            raise ValueError("v85 doit être un entier.") from error
        if vitesse_v85 <= 0:
            raise ValueError("v85 doit être positive.")

    geometry = _geometry_from_entry(entry)
    coords = [(float(lon), float(lat)) for lon, lat in geometry.coords]
    length = _length_m(coords)
    # CR-01: a segment is 100 m only when its measured length is 98–102 m.
    segmente_100m = 98.0 <= length <= 102.0

    return {
        "code": code,
        "route_id": route_ids[route_code],
        "pk_debut": pk_debut,
        "pk_fin": pk_fin,
        "longueur": round(length, 3),
        "geometrie": _ewkt(coords),
        "vitesse_limite": vitesse_limite,
        "vitesse_v85": vitesse_v85,
        "segmente_100m": segmente_100m,
    }


def _get_or_create_source(
    session: Session,
    nom: str,
    source_date: date,
    version: str,
) -> SourceDonnee:
    existing = session.scalars(
        select(SourceDonnee).where(
            SourceDonnee.nom == nom, SourceDonnee.version == version
        )
    ).first()
    if existing is not None:
        return existing
    source = SourceDonnee(
        nom=nom,
        date=source_date,
        version=version,
        description="Import de segments via POST /import/segments.",
    )
    session.add(source)
    session.flush()
    return source


def import_segments(
    session: Session,
    content: bytes,
    filename: str | None,
    source_nom: str,
    source_date: str,
    source_version: str,
    utilisateur_id: int | None = None,
) -> dict:
    """Parse, validate and upsert segments, then journal the import (CR-09)."""
    if len(content) > MAX_IMPORT_BYTES:
        raise TooLarge("Fichier trop volumineux (5 Mo maximum).")

    nom = (source_nom or "").strip()
    version = (source_version or "").strip()
    raw_date = (source_date or "").strip()
    if not nom or not version or not raw_date:
        raise InvalidImport(
            "source_nom, source_date et source_version sont obligatoires (CR-09)."
        )
    try:
        parsed_date = date.fromisoformat(raw_date)
    except ValueError as error:
        raise InvalidImport("source_date doit être une date ISO (AAAA-MM-JJ).") from error

    entries = _parse_entries(content, filename)
    route_ids = {
        code: route_id
        for code, route_id in session.execute(select(Route.code, Route.id))
    }
    source = _get_or_create_source(session, nom, parsed_date, version)

    inserted = 0
    updated = 0
    errors: list[dict] = []
    for entry in entries:
        try:
            values = _validate_entry(entry, route_ids)
        except ValueError as error:
            errors.append({"ligne": entry["index"], "raison": str(error)})
            continue
        existing = session.scalars(
            select(Segment).where(Segment.code == values["code"])
        ).first()
        if existing is None:
            session.add(Segment(**values, source_id=source.id))
            inserted += 1
        else:
            for field, value in values.items():
                setattr(existing, field, value)
            existing.source_id = source.id
            updated += 1

    total = inserted + updated + len(errors)
    valid_ratio = round((inserted + updated) / total, 3) if total else 0.0

    session.add(
        Historique(
            entite="import",
            identifiant=f"{nom} v{version}",
            ancienne_valeur=None,
            nouvelle_valeur=json.dumps(
                {
                    "inseres": inserted,
                    "mis_a_jour": updated,
                    "rejetes": len(errors),
                    "source_id": source.id,
                },
                ensure_ascii=False,
            ),
            utilisateur_id=utilisateur_id,
        )
    )
    session.flush()

    return {
        "inserted": inserted,
        "updated": updated,
        "rejected": len(errors),
        "errors": errors,
        "valid_ratio": valid_ratio,
        "source_id": source.id,
    }
