"""Indicative cost per catalogue unit (AR-10)."""

import pytest

from app.services.recommendation_rules import estimate_cost


def test_km_uses_the_segment_length():
    assert estimate_cost(2500, "km", 3000) == 7500


def test_chaussee_km_same_as_km():
    assert estimate_cost(1000, "chaussée.km", 40000) == 40000


def test_voie_km_multiplies_by_the_default_lane_count():
    assert estimate_cost(1000, "Voie.km", 3570, nb_voies=2) == 7140
    assert estimate_cost(500, "Voie.km", 240000, nb_voies=2) == 240000


def test_intersection_and_unite_count_one():
    assert estimate_cost(100, "intersection", 30000) == 30000
    assert estimate_cost(100, "unité", 200) == 200


def test_null_price_gives_none_never_zero():
    """Catalogue id 56 has no price."""
    assert estimate_cost(1000, "chaussée.km", None) is None


def test_no_countermeasure_rule_gives_none():
    assert estimate_cost(1000, None, None) is None


def test_unknown_unit_gives_none():
    assert estimate_cost(1000, "hectare", 100) is None


@pytest.mark.parametrize("length_km", [0.1, 1.0, 12.3])
def test_length_scales_linearly(length_km):
    value = estimate_cost(length_km * 1000, "km", 100)
    assert value == pytest.approx(length_km * 100, abs=0.01)
