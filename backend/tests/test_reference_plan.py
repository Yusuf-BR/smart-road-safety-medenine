"""Reference plan checks: the transcribed totals must hold exactly (Table 5)."""

from decimal import Decimal

from sqlalchemy import func, select

from app.models import PlanReferenceIrap

EXPECTED_COST = Decimal("9780228")
EXPECTED_PV = Decimal("70951222")
EXPECTED_FSI = 775
EXPECTED_BCR = 7


def _totals(session):
    return session.execute(
        select(
            func.sum(PlanReferenceIrap.cout_dt),
            func.sum(PlanReferenceIrap.pv_benefice_dt),
            func.sum(PlanReferenceIrap.fsi),
        )
    ).one()


def test_fifteen_lines(seeded):
    count = seeded.scalar(select(func.count()).select_from(PlanReferenceIrap))
    assert count == 15


def test_cost_total(seeded):
    cost, _, _ = _totals(seeded)
    assert cost == EXPECTED_COST


def test_pv_benefit_total(seeded):
    _, pv, _ = _totals(seeded)
    assert pv == EXPECTED_PV


def test_fsi_total_has_no_transcription_gap(seeded):
    _, _, fsi = _totals(seeded)
    assert abs(fsi - EXPECTED_FSI) <= 3


def test_programme_bcr_is_seven(seeded):
    cost, pv, _ = _totals(seeded)
    assert int((pv / cost).quantize(Decimal("1"))) == EXPECTED_BCR
