"""CR-14: a full report lifecycle never touches iRAP data. Plus a static scan."""

import hashlib
from pathlib import Path

import app
from app.models import Etoiles, Segment, SegmentAttribut
from sqlalchemy import select

from tests.report_helpers import make_jpeg, post_report, segment_midpoint

APP_DIR = Path(app.__file__).parent

FORBIDDEN_WRITES = (
    "SegmentAttribut(",
    "Etoiles(",
    "insert(SegmentAttribut",
    "insert(Etoiles",
    "update(SegmentAttribut",
    "update(Etoiles",
)


def _digest(rows) -> tuple[int, str]:
    values = [tuple(row) for row in rows]
    return len(values), hashlib.sha256(repr(values).encode("utf-8")).hexdigest()


def _stars(session):
    return _digest(
        session.execute(
            select(
                Etoiles.id,
                Etoiles.segment_id,
                Etoiles.usager,
                Etoiles.nombre_etoiles,
                Etoiles.periode,
            ).order_by(Etoiles.id)
        ).all()
    )


def _attributes(session):
    return _digest(
        session.execute(
            select(
                SegmentAttribut.segment_id,
                SegmentAttribut.obstacle_lateral_lt5m,
                SegmentAttribut.courbe_vitesse_gt80,
                SegmentAttribut.accotement_non_revetu,
                SegmentAttribut.glissiere_queue_de_carpe,
                SegmentAttribut.carrefour_T_tag_droite,
                SegmentAttribut.traversee_pieton_m,
                SegmentAttribut.pieton_sans_trottoir_gt40,
                SegmentAttribut.zone_urbaine_etroite,
                SegmentAttribut.marquage_degrade,
                SegmentAttribut.passage_pieton_non_eclaire,
                SegmentAttribut.route_3_voies_illisible,
                SegmentAttribut.densite_accidents_fsi_km_an,
                SegmentAttribut.risque_collectif,
                SegmentAttribut.source_id,
            ).order_by(SegmentAttribut.segment_id)
        ).all()
    )


def _speeds(session):
    return _digest(
        session.execute(
            select(Segment.id, Segment.vitesse_limite, Segment.vitesse_v85).order_by(
                Segment.id
            )
        ).all()
    )


def test_full_report_lifecycle_leaves_irap_data_untouched(seeded, session, client_as):
    stars_before = _stars(session)
    attributes_before = _attributes(session)
    speeds_before = _speeds(session)

    lon, lat = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), lat, lon, photo=make_jpeg()).json()
    responsable = client_as("responsable")

    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "en_cours"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "resolu"}
    ).status_code == 200
    assert responsable.delete(f"/reports/{report['id']}/photo").status_code == 200

    session.expire_all()
    assert _stars(session) == stars_before
    assert _attributes(session) == attributes_before
    assert _speeds(session) == speeds_before


def test_report_code_never_writes_irap_models():
    """Static guard: report services and router only read the segment."""
    candidates = [
        APP_DIR / "api" / "reports.py",
        APP_DIR / "services" / "reports.py",
        APP_DIR / "services" / "photos.py",
        APP_DIR / "services" / "report_categories.py",
    ]
    offenders: list[str] = []
    for path in candidates:
        text = path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN_WRITES:
            if pattern in text:
                offenders.append(f"{path.relative_to(APP_DIR)}: {pattern}")
    assert not offenders, offenders
