"""Seed checks: idempotency, source labels, row counts (CR-09)."""

import pytest
from sqlalchemy import func, select

from app.models import (
    AccidentAgrege,
    ContreMesure,
    Etoiles,
    PlanReferenceIrap,
    Route,
    Segment,
    SegmentAttribut,
    SourceDonnee,
)
from app.seed.run import run_seed

# Every imported table must point at a source_donnee row (CR-09).
IMPORTED_MODELS = {
    "route": Route,
    "segment": Segment,
    "segment_attribut": SegmentAttribut,
    "etoiles": Etoiles,
    "accident_agrege": AccidentAgrege,
    "contre_mesure": ContreMesure,
    "plan_reference_irap": PlanReferenceIrap,
}

# Tables filled only with DEMO rows; their source name must say DEMO.
DEMO_MODELS = ("route", "segment", "segment_attribut", "etoiles", "accident_agrege")


def test_seed_is_idempotent(session):
    first = run_seed(session)
    second = run_seed(session)
    assert first == second


def test_about_600_segments(seeded):
    count = seeded.scalar(select(func.count()).select_from(Segment))
    assert 600 <= count <= 700


def test_six_axes(seeded):
    codes = set(seeded.scalars(select(Route.code)))
    assert codes == {"RN1", "RN19", "RL941", "RR108", "RR117", "RR118"}


@pytest.mark.parametrize("table, model", IMPORTED_MODELS.items())
def test_every_imported_row_has_source(seeded, table, model):
    missing = seeded.scalar(
        select(func.count()).select_from(model).where(model.source_id.is_(None))
    )
    assert missing == 0, table


@pytest.mark.parametrize("table", DEMO_MODELS)
def test_demo_sources_are_labelled(seeded, table):
    model = IMPORTED_MODELS[table]
    not_demo = seeded.scalar(
        select(func.count())
        .select_from(model)
        .join(SourceDonnee, SourceDonnee.id == model.source_id)
        .where(SourceDonnee.nom.not_like("DEMO%"))
    )
    assert not_demo == 0, f"{table} rows must point at a DEMO source"


def test_demo_sources_contain_demo(seeded):
    names = list(seeded.scalars(select(SourceDonnee.nom)))
    demo_names = [name for name in names if name.startswith("DEMO")]
    assert len(demo_names) >= 4
    assert all("DEMO" in name for name in demo_names)
