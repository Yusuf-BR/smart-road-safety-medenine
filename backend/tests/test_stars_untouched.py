"""CR-02: scoring and generation never read-modify-write the stars table."""

import hashlib

from sqlalchemy import func, select

from app.models import Etoiles
from app.services.recommandations import generate_recommendations
from app.services.risk import compute_all


def _snapshot(session):
    """Row count and checksum of the whole stars table."""
    rows = session.execute(
        select(
            Etoiles.id,
            Etoiles.segment_id,
            Etoiles.usager,
            Etoiles.nombre_etoiles,
            Etoiles.periode,
            Etoiles.date_codage,
            Etoiles.source,
            Etoiles.source_id,
        ).order_by(Etoiles.id)
    ).all()
    digest = hashlib.sha256(repr([tuple(row) for row in rows]).encode("utf-8")).hexdigest()
    return len(rows), digest


def test_recompute_and_generate_leave_stars_identical(seeded):
    before = _snapshot(seeded)
    compute_all(seeded)
    generate_recommendations(seeded)
    seeded.flush()
    after = _snapshot(seeded)
    assert after == before


def test_recompute_does_not_change_a_star_value(seeded):
    sample = seeded.scalars(select(Etoiles).order_by(Etoiles.id).limit(1)).one()
    original = (sample.segment_id, sample.usager, sample.periode, sample.nombre_etoiles)
    compute_all(seeded)
    seeded.flush()
    seeded.expire_all()
    refreshed = seeded.get(Etoiles, sample.id)
    assert (
        refreshed.segment_id,
        refreshed.usager,
        refreshed.periode,
        refreshed.nombre_etoiles,
    ) == original
    assert seeded.scalar(select(func.count()).select_from(Etoiles)) > 0
