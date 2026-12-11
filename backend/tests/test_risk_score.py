"""The weighted score: weights, redistribution, explainability (CR-03, CR-04)."""

from dataclasses import replace
from typing import Any

import pytest
from app.seed import constants as C
from app.services.risk_score import MENTION, RiskInputs, compute_score

PARAMS = {key: float(value) for key, value in C.PARAMETRES.items()}

BASE_INPUTS = RiskInputs(
    vitesse_limite=50,
    vitesse_v85=70,
    etoiles_occupant_avant=3,
    densite_accidents_fsi_km_an=5.0,
    nb_signalements_valides=1,
    obstacle_lateral_lt5m=True,
    glissiere_queue_de_carpe=False,
    courbe_vitesse_gt80=False,
    carrefour_t_tag_droite=True,
    traversee_pieton_m=10.0,
    pieton_sans_trottoir_gt40=False,
)


def _all_available(**overrides: Any) -> RiskInputs:
    return replace(BASE_INPUTS, **overrides)


def test_nominal_weights_sum_to_100():
    keys = [
        "poids_vitesse",
        "poids_obstacles_lateraux",
        "poids_etoiles_occupants_inversees",
        "poids_densite_accidents_fsi",
        "poids_intersections_pietons",
        "poids_signalements_valides",
    ]
    assert sum(float(PARAMS[key]) for key in keys) == 100


def test_hand_computed_example_gives_49():
    """25*0.5 + 20*0.6 + 20*0.5 + 15*0.5 + 10*0.4 + 10*(1/3) = 49.33 -> 49."""
    result = compute_score(_all_available(), PARAMS)
    assert result["score"] == 49
    assert result["donnees_incompletes"] is False


def test_a_fully_risky_segment_approaches_100():
    result = compute_score(
        _all_available(
            vitesse_limite=110,
            etoiles_occupant_avant=1,
            densite_accidents_fsi_km_an=10,
            nb_signalements_valides=3,
            obstacle_lateral_lt5m=True,
            glissiere_queue_de_carpe=True,
            courbe_vitesse_gt80=True,
            carrefour_t_tag_droite=True,
            traversee_pieton_m=20,
            pieton_sans_trottoir_gt40=True,
        ),
        PARAMS,
    )
    assert result["score"] == 100
    assert result["classe"] == "noir"


def test_a_safe_segment_approaches_0():
    result = compute_score(
        _all_available(
            vitesse_limite=30,
            vitesse_v85=30,
            etoiles_occupant_avant=5,
            densite_accidents_fsi_km_an=0,
            nb_signalements_valides=0,
            obstacle_lateral_lt5m=False,
            carrefour_t_tag_droite=False,
        ),
        PARAMS,
    )
    assert result["score"] == 0
    assert result["classe"] == "vert"


def test_missing_factor_redistributes_weights_and_flags_incomplete():
    result = compute_score(_all_available(etoiles_occupant_avant=None), PARAMS)
    stars = next(f for f in result["facteurs"] if f["key"] == "occupants_inverses")
    assert stars["statut"] == "manquant"
    assert stars["poids_effectif"] == 0
    assert stars["contribution"] == 0
    assert result["donnees_incompletes"] is True

    used = [f for f in result["facteurs"] if f["statut"] == "utilise"]
    assert sum(f["poids_effectif"] for f in used) == pytest.approx(100, abs=0.05)


def test_missing_attributes_remove_two_factors():
    result = compute_score(
        RiskInputs(vitesse_limite=90, vitesse_v85=90), PARAMS
    )
    statuses = {f["key"]: f["statut"] for f in result["facteurs"]}
    assert statuses["obstacles"] == "manquant"
    assert statuses["intersections"] == "manquant"
    assert result["donnees_incompletes"] is True


def test_contributions_sum_to_the_score_within_rounding():
    result = compute_score(_all_available(), PARAMS)
    assert sum(f["contribution"] for f in result["facteurs"]) == pytest.approx(
        result["score"], abs=1
    )


def test_every_factor_has_all_fields():
    result = compute_score(_all_available(), PARAMS)
    fields = {
        "key",
        "libelle",
        "poids_nominal",
        "poids_effectif",
        "valeur_brute",
        "valeur_normalisee",
        "contribution",
        "statut",
    }
    for factor in result["facteurs"]:
        assert fields <= set(factor)
    assert result["mention"] == MENTION
    assert result["version_formule"]


def test_score_always_between_0_and_100():
    for speed in (None, 0, 30, 110, 300):
        result = compute_score(_all_available(vitesse_limite=speed), PARAMS)
        assert 0 <= result["score"] <= 100
