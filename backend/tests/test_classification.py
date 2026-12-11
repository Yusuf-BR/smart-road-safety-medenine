"""Five risk classes, boundaries and colours (CR-04, D1)."""

import pytest

from app.services.classification import (
    CLASSES,
    bounds_from_params,
    class_metadata,
    classify_score,
)
from app.seed import constants as C


@pytest.mark.parametrize(
    "score,expected",
    [(0, 1), (20, 1), (21, 2), (40, 2), (41, 3), (60, 3), (61, 4), (80, 4), (81, 5), (100, 5)],
)
def test_boundaries(score, expected):
    assert classify_score(score) == expected


def test_scores_are_rounded_before_classification():
    assert classify_score(20.4) == 1
    assert classify_score(20.5) == 1  # round(20.5) == 20 (banker's rounding)
    assert classify_score(20.6) == 2


def test_five_classes_with_expected_colours():
    assert [entry["color"] for entry in CLASSES] == [
        "#2E9E4F",
        "#F2D43D",
        "#F28C28",
        "#D62728",
        "#111111",
    ]
    assert [entry["key"] for entry in CLASSES] == [
        "vert",
        "jaune",
        "orange",
        "rouge",
        "noir",
    ]
    assert [entry["label"] for entry in CLASSES] == [
        "faible",
        "faible à modéré",
        "modéré",
        "modéré à élevé",
        "élevé",
    ]


def test_metadata_of_a_score():
    meta = class_metadata(85)
    assert meta == {
        "classe_index": 5,
        "classe": "noir",
        "classe_label": "élevé",
        "color": "#111111",
    }


def test_bounds_read_from_parameters():
    params = {key: float(value) for key, value in C.PARAMETRES.items()}
    assert bounds_from_params(params) == (20.0, 40.0, 60.0, 80.0)
