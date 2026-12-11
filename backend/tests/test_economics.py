"""Annuity factor and BCR (CR-07): the Table 5 lines are recomputable."""

from decimal import Decimal

import pytest

from app.seed import constants as C
from app.services.economics import annuity_factor, bcr
from app.services.recommendation_rules import is_qualified


def test_annuity_factor_12_percent_20_years():
    assert annuity_factor(0.12, 20) == pytest.approx(7.469, abs=0.001)


def test_annuity_factor_zero_rate_is_the_number_of_years():
    assert annuity_factor(0, 20) == 20


def test_bcr_of_bands_rugueuses_matches_the_report():
    """Line 12 of Table 5: 6 059 837 / 14 991 = 404 (rounded)."""
    value = bcr(6059837, 14991)
    assert value is not None
    assert round(value) == 404


@pytest.mark.parametrize("line", C.REFERENCE_PLAN, ids=[row[0] for row in C.REFERENCE_PLAN])
def test_every_table5_line_recomputes_its_stored_bcr(line):
    rang, _libelle, _quantite, _unite, _fsi, pv, cout, stored = line
    value = bcr(float(Decimal(pv)), float(Decimal(cout)))
    assert value is not None
    assert round(value) == stored, rang


def test_bcr_is_none_when_a_value_is_missing():
    assert bcr(None, 1000) is None
    assert bcr(1000, None) is None
    assert bcr(1000, 0) is None


def test_bcr_threshold_qualification():
    params = {"seuil_bcr": "2"}
    assert is_qualified(3, params) is True
    assert is_qualified(2, params) is False  # strictly above 2
    assert is_qualified(None, params) is False
