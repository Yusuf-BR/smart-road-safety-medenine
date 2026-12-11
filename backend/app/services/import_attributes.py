"""Admin import of segment attributes (CA-07, CR-09).

This is an **administrator data import**, distinct from citizen reports: it
updates `segment_attribut` only and never touches `etoiles`, segment geometry or
speeds (CR-02, CR-14). Every row is validated on its own; missing source metadata
is a 422. A successful import asks the admin to recompute the scores.
"""

import csv
import io
import json
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Historique, Segment, SegmentAttribut, SourceDonnee
from app.services.import_segments import MAX_IMPORT_BYTES, InvalidImport, TooLarge

BOOLEAN_FIELDS = (
    "obstacle_lateral_lt5m",
    "courbe_vitesse_gt80",
    "accotement_non_revetu",
    "glissiere_queue_de_carpe",
    "carrefour_T_tag_droite",
    "pieton_sans_trottoir_gt40",
    "zone_urbaine_etroite",
    "marquage_degrade",
    "passage_pieton_non_eclaire",
    "route_3_voies_illisible",
)

FLOAT_FIELDS = (
    "traversee_pieton_m",
    "densite_accidents_fsi_km_an",
    "risque_collectif",
)

ATTRIBUTE_FIELDS = BOOLEAN_FIELDS + FLOAT_FIELDS


def _parse_csv(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise InvalidImport("fichier CSV vide.")
    fields = {name.strip() for name in reader.fieldnames if name}
    if "segment_id" not in fields and "segment_code" not in fields:
        raise InvalidImport("colonne segment_id ou segment_code manquante.")
    missing = set(ATTRIBUTE_FIELDS) - fields
    if missing:
        raise InvalidImport("colonnes manquantes : " + ", ".join(sorted(missing)))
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
        {"index": number, "data": feature.get("properties") or {}}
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
    stripped = text.lstrip()
    if stripped.startswith(("{", "[")):
        return _parse_geojson(text)
    return _parse_csv(text)


def _parse_bool(value: object, field: str) -> bool:
    text = "" if value is None else str(value).strip().lower()
    if text in ("true", "1", "oui", "yes"):
        return True
    if text in ("false", "0", "non", "no"):
        return False
    raise ValueError(f"{field} doit être un booléen (true/false).")


def _parse_float(value: object, field: str) -> float | None:
    text = "" if value is None else str(value).strip()
    if text == "":
        if field == "traversee_pieton_m":
            return None
        raise ValueError(f"{field} est obligatoire.")
    try:
        number = float(text)
    except ValueError as error:
        raise ValueError(f"{field} doit être un nombre.") from error
    if number < 0:
        raise ValueError(f"{field} doit être positif ou nul.")
    return number


def _validate_entry(
    entry: dict, codes: set[str], ids: set[int]
) -> tuple[int | str, dict]:
    row = entry["data"]
    raw_code = row.get("segment_code")
    code = raw_code.strip() if isinstance(raw_code, str) else ""
    if code:
        if code not in codes:
            raise ValueError(f"segment inconnu : {code}.")
        return code, _parse_values(row)

    raw_id = row.get("segment_id")
    if raw_id is None or str(raw_id).strip() == "":
        raise ValueError("segment_id ou segment_code manquant.")
    try:
        identifier = int(str(raw_id).strip())
    except ValueError as error:
        raise ValueError("segment_id invalide.") from error
    if identifier not in ids:
        raise ValueError(f"segment inconnu : {identifier}.")
    return identifier, _parse_values(row)


def _parse_values(row: dict) -> dict:
    return {
        field: _parse_field(field, row.get(field)) for field in ATTRIBUTE_FIELDS
    }


def _parse_field(field: str, value: object):
    if field in BOOLEAN_FIELDS:
        return _parse_bool(value, field)
    return _parse_float(value, field)


def _get_or_create_source(
    session: Session, nom: str, source_date: date, version: str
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
        description="Import d'attributs de segments via POST /import/segment-attributes.",
    )
    session.add(source)
    session.flush()
    return source


def import_attributes(
    session: Session,
    content: bytes,
    filename: str | None,
    source_nom: str,
    source_date: str,
    source_version: str,
    utilisateur_id: int | None = None,
) -> dict:
    """Parse, validate and upsert `segment_attribut` rows, then journal it."""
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
    segment_rows = session.execute(select(Segment.code, Segment.id)).all()
    codes = {code for code, _identifier in segment_rows}
    ids = {identifier for _code, identifier in segment_rows}
    id_by_code = {code: identifier for code, identifier in segment_rows}

    source = _get_or_create_source(session, nom, parsed_date, version)

    inserted = 0
    updated = 0
    errors: list[dict] = []
    for entry in entries:
        try:
            key, values = _validate_entry(entry, codes, ids)
            segment_id = id_by_code[key] if isinstance(key, str) else key
        except ValueError as error:
            errors.append({"ligne": entry["index"], "raison": str(error)})
            continue

        existing = session.get(SegmentAttribut, segment_id)
        if existing is None:
            session.add(
                SegmentAttribut(segment_id=segment_id, **values, source_id=source.id)
            )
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
            entite="import_attributs",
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
        "recompute_required": True,
    }
