"""Fill the database with demo and transcribed data.

Run from `backend/`:

    python -m app.seed.run

The seed is idempotent: every insert is an upsert on a natural key, so running
it twice gives the same row counts. All generated data is labelled DEMO through
`source_donnee` (CR-09). No star is computed (CR-02).
"""

import random
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import Base, SessionLocal, engine
from app.models import (
    AccidentAgrege,
    ContreMesure,
    Etoiles,
    Parametre,
    PlanReferenceIrap,
    Route,
    Segment,
    SegmentAttribut,
    SourceDonnee,
    Utilisateur,
)
from app.models.enums import PERIODES, USAGERS
from app.seed import constants as C
from app.seed.attributs_seed import build_attributs, is_safe_stretch, is_tejra
from app.seed.catalogue import read_catalogue
from app.seed.reference_plan import reference_plan_rows
from app.seed.segments_seed import build_all_segments
from app.seed.stars import build_runs, counts_from_percentages
from app.seed.upsert import upsert
from app.seed.users_seed import seed_users

STAR_SEED = 42
ACCIDENT_SEED = 777
ATTRIBUT_SEED = 4242


def seed_sources(session: Session) -> dict[str, int]:
    """Insert the source_donnee rows and return {name: id}."""
    upsert(session, SourceDonnee, C.SOURCES, ["nom", "version"])
    session.flush()
    return {
        nom: source_id
        for nom, source_id in session.execute(select(SourceDonnee.nom, SourceDonnee.id))
    }


def seed_parametres(session: Session) -> None:
    """Insert version 1 of every parameter. Existing versions are never updated."""
    rows = [
        {"cle": cle, "valeur": valeur, "version": 1}
        for cle, valeur in C.PARAMETRES.items()
    ]
    upsert(session, Parametre, rows, ["cle", "version"], update=False)


def seed_routes(session: Session, source_id: int) -> dict[str, int]:
    """Insert the six axes and return {code: id}."""
    rows = [{**route, "source_id": source_id} for route in C.ROUTES]
    upsert(session, Route, rows, ["code"])
    session.flush()
    return {
        code: route_id for code, route_id in session.execute(select(Route.code, Route.id))
    }


def seed_catalogue(session: Session, source_id: int) -> None:
    """Load Annex A from the CSV, exact ids and prices (CR-08)."""
    rows = [{**row, "source_id": source_id} for row in read_catalogue()]
    upsert(session, ContreMesure, rows, ["id_irap"])


def seed_reference_plan(session: Session, source_id: int) -> None:
    """Load the 15 lines of Table 5."""
    upsert(session, PlanReferenceIrap, reference_plan_rows(source_id), ["rang"])


def seed_segments(session: Session, route_ids: dict[str, int], source_id: int) -> list[dict]:
    """Insert segments, then return them with their database id."""
    rows = [
        {
            "code": segment.code,
            "route_id": route_ids[segment.route_code],
            "pk_debut": segment.pk_debut,
            "pk_fin": segment.pk_fin,
            "longueur": segment.longueur,
            "geometrie": segment.ewkt,
            "vitesse_limite": segment.vitesse_limite,
            "vitesse_v85": segment.vitesse_v85,
            "segmente_100m": segment.segmente_100m,
            "source_id": source_id,
        }
        for segment in build_all_segments()
    ]
    upsert(session, Segment, rows, ["code"])
    session.flush()

    result = []
    query = (
        select(
            Segment.id,
            Segment.code,
            Segment.pk_debut,
            Segment.pk_fin,
            Segment.longueur,
            Segment.vitesse_v85,
            Segment.vitesse_limite,
            Segment.segmente_100m,
            Route.code.label("route_code"),
        )
        .join(Route, Route.id == Segment.route_id)
        .order_by(Route.code, Segment.pk_debut, Segment.code)
    )
    for row in session.execute(query):
        result.append(dict(row._mapping))
    return result


def _force_stars(
    members: list[dict], sequence: list[int], forced: dict[int, int]
) -> list[int]:
    """Give the forced segments their star without changing the distribution.

    A forced segment that has another value is swapped with a segment of the
    same route that already has the target value, so the counts stay identical.
    The star is an imported DEMO value, never computed from attributes (CR-02).
    """
    sequence = list(sequence)
    for index, segment in enumerate(members):
        target = forced.get(segment["id"])
        if target is None or sequence[index] == target:
            continue
        for donor, other in enumerate(members):
            if other["id"] in forced or sequence[donor] != target:
                continue
            sequence[donor] = sequence[index]
            sequence[index] = target
            break
    return sequence


def seed_stars(session: Session, segments: list[dict], source_id: int) -> None:
    """Insert demo star rows per segment, usager and period (CR-02).

    Each route gets its own coherent run sequence, so the map shows stretches
    instead of random noise. RN1 occupants use the report-calibrated targets.
    """
    rng = random.Random(STAR_SEED)
    route_codes = sorted({segment["route_code"] for segment in segments})
    forced_stars = {
        segment["id"]: C.TEJRA_STARS_BEFORE
        for segment in segments
        if is_tejra(segment)
    }
    forced_stars.update(
        {
            segment["id"]: C.SAFE_STARS_BEFORE
            for segment in segments
            if is_safe_stretch(segment)
        }
    )
    rows: list[dict] = []

    for usager in USAGERS:
        for periode in PERIODES:
            date_codage = C.STAR_DATE_BEFORE if periode == "avant" else C.STAR_DATE_AFTER
            for route_code in route_codes:
                members = [s for s in segments if s["route_code"] == route_code]
                if usager == "occupant" and route_code == "RN1":
                    targets = C.RN1_OCCUPANT_TARGETS[periode]
                else:
                    targets = C.GENERIC_TARGETS[usager][periode]
                counts = counts_from_percentages(targets, len(members))
                sequence = build_runs(counts, rng)
                if usager == "occupant" and periode == "avant" and forced_stars:
                    sequence = _force_stars(members, sequence, forced_stars)
                for segment, stars in zip(members, sequence):
                    rows.append(
                        {
                            "segment_id": segment["id"],
                            "usager": usager,
                            "nombre_etoiles": stars,
                            "periode": periode,
                            "date_codage": date_codage,
                            "source": "DEMO – calibré sur iRAP/ONSR 2022",
                            "source_id": source_id,
                        }
                    )
    upsert(session, Etoiles, rows, ["segment_id", "usager", "periode"])


def seed_accidents(
    session: Session, segments: list[dict], source_id: int
) -> dict[int, float]:
    """Insert demo aggregated accidents and return F&SI density per segment."""
    rng = random.Random(ACCIDENT_SEED)
    rows: list[dict] = []

    for segment in segments:
        tejra = is_tejra(segment)
        safe = is_safe_stretch(segment)
        probability = C.DEATH_PROBABILITY.get(
            segment["route_code"], C.DEFAULT_DEATH_PROBABILITY
        )
        for year in C.ACCIDENT_YEARS:
            if tejra:
                deaths = C.TEJRA_DEATH_PER_YEAR
                serious = C.TEJRA_SERIOUS_PER_YEAR
            elif safe:
                deaths = 0
                serious = 0
            else:
                deaths = 1 if rng.random() < probability else 0
                serious = 0
                if deaths:
                    serious = rng.randint(1, 2)
                elif rng.random() < 0.05:
                    serious = 1
            rows.append(
                {
                    "segment_id": segment["id"],
                    "annee": year,
                    "nb_deces": deaths,
                    "nb_blesses_graves": serious,
                    "source_id": source_id,
                }
            )
    upsert(session, AccidentAgrege, rows, ["segment_id", "annee"])

    # F&SI per km per year, used by the future risk score (module 4).
    length_km = {segment["id"]: segment["longueur"] / 1000 for segment in segments}
    totals: dict[int, int] = {}
    for row in rows:
        totals[row["segment_id"]] = (
            totals.get(row["segment_id"], 0) + row["nb_deces"] + row["nb_blesses_graves"]
        )
    return {
        segment_id: round(total / len(C.ACCIDENT_YEARS) / length_km[segment_id], 3)
        for segment_id, total in totals.items()
    }


def seed_attributs(
    session: Session, segments: list[dict], densites: dict[int, float], source_id: int
) -> None:
    """Insert the DEMO attributes needed by RG-01..RG-12 (decision D2)."""
    rows = build_attributs(segments, densites, source_id, seed=ATTRIBUT_SEED)
    upsert(session, SegmentAttribut, rows, ["segment_id"])


def count_rows(session: Session, model) -> int:
    """Row count of one table."""
    return session.scalar(select(func.count()).select_from(model)) or 0


def run_seed(session: Session) -> dict[str, int]:
    """Run the whole seed in one transaction and return the row counts."""
    Base.metadata.create_all(session.get_bind())

    sources = seed_sources(session)
    seed_users(session)
    seed_parametres(session)
    route_ids = seed_routes(session, sources[C.SOURCE_GEOMETRY])
    seed_catalogue(session, sources[C.SOURCE_CATALOGUE])
    seed_reference_plan(session, sources[C.SOURCE_PLAN])
    segments = seed_segments(session, route_ids, sources[C.SOURCE_GEOMETRY])
    seed_stars(session, segments, sources[C.SOURCE_STARS])
    densites = seed_accidents(session, segments, sources[C.SOURCE_ACCIDENTS])
    seed_attributs(session, segments, densites, sources[C.SOURCE_ATTRIBUTS])

    session.commit()

    return {
        "routes": count_rows(session, Route),
        "segments": count_rows(session, Segment),
        "etoiles": count_rows(session, Etoiles),
        "accident_agrege": count_rows(session, AccidentAgrege),
        "segment_attribut": count_rows(session, SegmentAttribut),
        "contre_mesure": count_rows(session, ContreMesure),
        "plan_reference_irap": count_rows(session, PlanReferenceIrap),
        "parametre": count_rows(session, Parametre),
        "source_donnee": count_rows(session, SourceDonnee),
        "utilisateur": count_rows(session, Utilisateur),
    }


def main() -> None:
    """Entry point: `python -m app.seed.run`."""
    with SessionLocal() as session:
        counts = run_seed(session)
    report = ", ".join(f"{table}={count}" for table, count in counts.items())
    print(f"Seed terminé. {report}")


if __name__ == "__main__":
    main()
