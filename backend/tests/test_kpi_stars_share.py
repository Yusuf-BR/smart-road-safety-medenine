"""TB-06: length-weighted share of km at 3 stars or more (read-only, CR-02)."""

import pytest

from app.services.dashboard import weighted_share_3plus


def test_weighted_share_is_verified_on_a_synthetic_case():
    assert weighted_share_3plus([]) is None
    assert weighted_share_3plus([(0, 5)]) is None
    assert weighted_share_3plus([(100, 1), (100, 2)]) == 0.0
    assert weighted_share_3plus([(100, 2), (900, 4)]) == 90.0
    assert weighted_share_3plus([(100, 3)]) == 100.0
    assert weighted_share_3plus([(100, 2), (300, 5), (600, 4)]) == 90.0


def test_rn1_share_matches_the_report(seeded, client_as):
    body = client_as("responsable").get("/dashboard/kpis").json()
    by_route = {item["route"]: item for item in body["etoiles_par_route"]}

    assert len(by_route) >= 6
    rn1 = by_route["RN1"]
    assert rn1["avant_pct"] == pytest.approx(32.97, abs=2.0)
    assert rn1["apres_pct"] == pytest.approx(99.73, abs=2.0)
    assert rn1["unite"] == "% de km à 3 étoiles ou plus"
    assert rn1["source"]["demo"] is True
