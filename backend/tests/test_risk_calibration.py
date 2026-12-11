"""Risk calibration (D12): the DEMO seed follows the report's qualitative ranking.

The report ranks RN1 and RN19 as the most dangerous axes and RL941 as a
high-risk road. The seeded data must reproduce that order, must use the five
classes, and must keep the Tejra hotspot at the worst level. No tolerance is
allowed on the score itself: only the qualitative order is frozen.
"""

import pytest
from sqlalchemy import func, select

from app.models import Recommandation, Risque, Route, Segment, SegmentAttribut
from app.seed import constants as C
from app.services.recommandations import generate_recommendations
from app.services.risk import compute_all


@pytest.fixture()
def computed(seeded):
    """Session with every segment scored (same transaction as the test)."""
    compute_all(seeded)
    seeded.flush()
    return seeded


def _mean_score_by_route(session) -> dict[str, float]:
    rows = session.execute(
        select(Route.code, func.avg(Risque.score))
        .select_from(Risque)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .group_by(Route.code)
    ).all()
    return {code: float(mean) for code, mean in rows}


def test_rn1_and_rn19_score_above_rl941(computed):
    means = _mean_score_by_route(computed)
    assert means["RN1"] > means["RL941"], means
    assert means["RN19"] > means["RL941"], means


def test_tejra_segments_are_all_class_5(computed):
    rows = computed.execute(
        select(Risque.classe)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .where(
            Route.code == "RN1",
            Segment.pk_debut >= C.TEJRA_PK_START,
            Segment.pk_debut < C.TEJRA_PK_END,
        )
    ).scalars().all()
    assert len(rows) == 10
    assert set(rows) == {"noir"}


def test_seeded_data_uses_all_five_classes(computed):
    classes = computed.execute(select(Risque.classe).distinct()).scalars().all()
    assert set(classes) == {"vert", "jaune", "orange", "rouge", "noir"}


def test_rg01_and_rg03_counts_differ(computed):
    generate_recommendations(computed)
    counts = dict(
        computed.execute(
            select(Recommandation.regle, func.count()).group_by(Recommandation.regle)
        ).all()
    )
    assert counts.get("RG-01", 0) > 0
    assert counts.get("RG-03", 0) > 0
    assert counts["RG-01"] != counts["RG-03"]


def test_obstacles_also_on_straights(seeded):
    """96 % of fast curves have an obstacle, but curves are a minority of them."""
    total = seeded.scalar(
        select(func.count()).select_from(SegmentAttribut).where(
            SegmentAttribut.obstacle_lateral_lt5m.is_(True)
        )
    )
    on_curve = seeded.scalar(
        select(func.count()).select_from(SegmentAttribut).where(
            SegmentAttribut.obstacle_lateral_lt5m.is_(True),
            SegmentAttribut.courbe_vitesse_gt80.is_(True),
        )
    )
    assert total > 0
    assert on_curve < total / 2, (on_curve, total)


def test_fast_curves_mostly_carry_an_obstacle(seeded):
    curves = seeded.scalar(
        select(func.count()).select_from(SegmentAttribut).where(
            SegmentAttribut.courbe_vitesse_gt80.is_(True)
        )
    )
    curves_with_obstacle = seeded.scalar(
        select(func.count()).select_from(SegmentAttribut).where(
            SegmentAttribut.courbe_vitesse_gt80.is_(True),
            SegmentAttribut.obstacle_lateral_lt5m.is_(True),
        )
    )
    assert curves > 0
    assert curves_with_obstacle / curves >= 0.90
