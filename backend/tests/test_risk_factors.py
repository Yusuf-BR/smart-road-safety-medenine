"""Each factor at its boundaries and every missing case (module 4)."""

import pytest

from app.seed import constants as C
from app.services.risk_factors import (
    accident_density_factor,
    clamp,
    intersections_factor,
    obstacles_factor,
    reports_factor,
    speed_factor,
    stars_factor,
)

PARAMS = {key: float(value) for key, value in C.PARAMETRES.items()}


def test_clamp():
    assert clamp(-1) == 0
    assert clamp(0.5) == 0.5
    assert clamp(2) == 1


def test_speed_factor_boundaries():
    assert speed_factor(30, PARAMS) == 0
    assert speed_factor(110, PARAMS) == 1
    assert speed_factor(70, PARAMS) == 0.5
    assert speed_factor(10, PARAMS) == 0  # clamped
    assert speed_factor(150, PARAMS) == 1  # clamped
    assert speed_factor(None, PARAMS) is None


def test_obstacles_sub_weights():
    assert obstacles_factor(True, False, False, PARAMS) == pytest.approx(0.6)
    assert obstacles_factor(False, True, False, PARAMS) == pytest.approx(0.2)
    assert obstacles_factor(False, False, True, PARAMS) == pytest.approx(0.2)
    assert obstacles_factor(True, True, True, PARAMS) == pytest.approx(1.0)
    assert obstacles_factor(False, False, False, PARAMS) == 0
    assert obstacles_factor(None, None, None, PARAMS) is None


def test_obstacles_treat_a_single_known_flag_as_false_for_the_others():
    assert obstacles_factor(True, None, None, PARAMS) == pytest.approx(0.6)


def test_stars_factor_is_inverted():
    assert stars_factor(1) == 1
    assert stars_factor(5) == 0
    assert stars_factor(3) == 0.5
    assert stars_factor(None) is None


def test_accident_density_factor():
    assert accident_density_factor(0, PARAMS) == 0
    assert accident_density_factor(10, PARAMS) == 1
    assert accident_density_factor(5, PARAMS) == 0.5
    assert accident_density_factor(20, PARAMS) == 1  # clamped
    assert accident_density_factor(None, PARAMS) is None


def test_intersections_sub_weights():
    assert intersections_factor(True, False, None, PARAMS) == pytest.approx(0.4)
    assert intersections_factor(False, True, None, PARAMS) == pytest.approx(0.4)
    assert intersections_factor(False, False, 14, PARAMS) == pytest.approx(0.2)
    assert intersections_factor(True, True, 20, PARAMS) == pytest.approx(1.0)
    assert intersections_factor(False, False, 12, PARAMS) == 0  # not wider than 12
    assert intersections_factor(None, None, None, PARAMS) is None


def test_reports_factor():
    assert reports_factor(0, PARAMS) == 0
    assert reports_factor(1, PARAMS) == pytest.approx(1 / 3)
    assert reports_factor(3, PARAMS) == 1
    assert reports_factor(10, PARAMS) == 1
