"""V85 mapping of Table 2, per route and per RR108 half (CR-05).

The values are stored, not computed. This test freezes the mapping so a later
edit to the speed data is visible.
"""

import pytest
from sqlalchemy import select

from app.models import Route, Segment

EXPECTED = {
    "RN1": {75},  # Hassi Amor measured at 75; Gabès–Médenine reuses 75 (D5)
    "RN19": {96},
    "RL941": {81},
    "RR117": {90, 96},  # El May 90, côté Zarzis 96
    "RR108": {92, 84},  # point 1 = 92, point 2 = 84
    "RR118": {100},
}


def _v85_by_route(session) -> dict[str, dict[str, int]]:
    rows = session.execute(
        select(Route.code, Segment.code, Segment.vitesse_v85).join(
            Route, Route.id == Segment.route_id
        )
    )
    values: dict[str, dict[str, int]] = {}
    for route_code, segment_code, v85 in rows:
        values.setdefault(route_code, {})[segment_code] = v85
    return values


def test_v85_per_route(seeded):
    values = _v85_by_route(seeded)
    assert set(values) == set(EXPECTED)
    for route_code, expected in EXPECTED.items():
        assert set(values[route_code].values()) == expected, route_code


def test_v85_per_rr108_half(seeded):
    """RR108 first half uses point 1 (92), second half point 2 (84)."""
    values = _v85_by_route(seeded)["RR108"]
    first = {v85 for code, v85 in values.items() if code.startswith("RR108-1")}
    second = {v85 for code, v85 in values.items() if code.startswith("RR108-2")}
    assert first == {92}
    assert second == {84}


def test_v85_per_rr117_itineraire(seeded):
    values = _v85_by_route(seeded)["RR117"]
    el_may = {v85 for code, v85 in values.items() if code.startswith("RR117-1")}
    zarzis = {v85 for code, v85 in values.items() if code.startswith("RR117-2")}
    assert el_may == {90}
    assert zarzis == {96}


@pytest.mark.parametrize("route_code, v85", [("RN1", 75), ("RN19", 96), ("RL941", 81)])
def test_coded_routes_are_single_valued(seeded, route_code, v85):
    values = _v85_by_route(seeded)[route_code]
    assert values and set(values.values()) == {v85}
