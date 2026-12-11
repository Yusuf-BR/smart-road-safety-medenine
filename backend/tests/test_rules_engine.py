"""RG-01..RG-12: positive and negative cases, justifications, countermeasures."""

import pytest

from app.seed import constants as C
from app.services.recommendation_rules import (
    RULE_COUNTERMEASURES,
    RuleContext,
    evaluate_rules,
)

PARAMS = {key: float(value) for key, value in C.PARAMETRES.items()}


def _rules(context: RuleContext) -> set[str]:
    return {hit.regle for hit in evaluate_rules(context, PARAMS)}


@pytest.mark.parametrize(
    "regle,field,value",
    [
        ("RG-01", "obstacle_lateral_lt5m", True),
        ("RG-02", "glissiere_queue_de_carpe", True),
        ("RG-04", "accotement_non_revetu", True),
        ("RG-05", "carrefour_T_tag_droite", True),
        ("RG-06", "traversee_pieton_m", 15.0),
        ("RG-07", "pieton_sans_trottoir_gt40", True),
        ("RG-10", "marquage_degrade", True),
        ("RG-11", "passage_pieton_non_eclaire", True),
        ("RG-12", "route_3_voies_illisible", True),
    ],
)
def test_single_flag_rules_fire_and_stay_silent(regle, field, value):
    assert regle in _rules(RuleContext(**{field: value}))
    assert regle not in _rules(RuleContext())


def test_rg_03_needs_both_conditions():
    both = RuleContext(courbe_vitesse_gt80=True, obstacle_lateral_lt5m=True, v85=100)
    assert "RG-03" in _rules(both)
    assert "RG-03" not in _rules(RuleContext(courbe_vitesse_gt80=True, v85=100))
    assert "RG-03" not in _rules(RuleContext(obstacle_lateral_lt5m=True, v85=100))


def test_rg_08_needs_narrow_urban_and_speed_above_30():
    firing = RuleContext(zone_urbaine_etroite=True, retained_speed=50)
    assert "RG-08" in _rules(firing)
    assert "RG-08" not in _rules(RuleContext(zone_urbaine_etroite=True, retained_speed=30))
    assert "RG-08" not in _rules(RuleContext(retained_speed=90))


def test_rg_09_compares_v85_with_the_recommended_limit():
    assert "RG-09" in _rules(RuleContext(v85=100))
    assert "RG-09" not in _rules(RuleContext(v85=70))
    assert "RG-09" not in _rules(RuleContext(v85=None))


def test_rg_06_needs_a_crossing_wider_than_12_m():
    assert "RG-06" in _rules(RuleContext(traversee_pieton_m=12.1))
    assert "RG-06" not in _rules(RuleContext(traversee_pieton_m=12.0))


def test_rules_12_to_1_are_covered_by_the_engine():
    context = RuleContext(
        obstacle_lateral_lt5m=True,
        glissiere_queue_de_carpe=True,
        courbe_vitesse_gt80=True,
        accotement_non_revetu=True,
        carrefour_T_tag_droite=True,
        traversee_pieton_m=15,
        pieton_sans_trottoir_gt40=True,
        zone_urbaine_etroite=True,
        retained_speed=60,
        v85=100,
        marquage_degrade=True,
        passage_pieton_non_eclaire=True,
        route_3_voies_illisible=True,
    )
    assert _rules(context) == {f"RG-{index:02d}" for index in range(1, 13)}


def test_rg_12_has_no_countermeasure():
    hits = evaluate_rules(RuleContext(route_3_voies_illisible=True), PARAMS)
    hit = next(h for h in hits if h.regle == "RG-12")
    assert hit.contre_mesure_id is None
    assert hit.alternatives == ()


def test_countermeasure_table_matches_the_spec():
    assert RULE_COUNTERMEASURES["RG-01"] == (41, (42, 45, 46))
    assert RULE_COUNTERMEASURES["RG-06"] == (35, (194,))
    assert RULE_COUNTERMEASURES["RG-08"] == (57, (56,))
    assert RULE_COUNTERMEASURES["RG-11"] == (76, ())


def test_justifications_quote_the_real_values():
    by_rule = {
        hit.regle: hit.justification
        for hit in evaluate_rules(
            RuleContext(
                traversee_pieton_m=14.5,
                v85=100,
                zone_urbaine_etroite=True,
                retained_speed=60,
                obstacle_lateral_lt5m=True,
                courbe_vitesse_gt80=True,
            ),
            PARAMS,
        )
    }
    assert "14.5 m" in by_rule["RG-06"]
    assert "100 km/h" in by_rule["RG-09"]
    assert "60 km/h" in by_rule["RG-08"]
    assert "100 km/h" in by_rule["RG-03"]


def test_multiple_hits_on_one_segment():
    context = RuleContext(
        obstacle_lateral_lt5m=True,
        accotement_non_revetu=True,
        marquage_degrade=True,
        v85=100,
    )
    assert len(evaluate_rules(context, PARAMS)) >= 4
