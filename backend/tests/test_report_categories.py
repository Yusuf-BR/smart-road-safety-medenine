"""GET /reports/categories and /reports/notice: seven categories and notice."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.report_categories import CATEGORY_KEYS

EXPECTED_KEYS = [
    "nids_de_poule",
    "signalisation",
    "obstacles",
    "danger_pieton",
    "eclairage",
    "intersection",
    "autre_danger",
]


def test_requires_a_token(seeded):
    assert TestClient(app).get("/reports/categories").status_code == 401
    assert TestClient(app).get("/reports/notice").status_code == 401


def test_exactly_seven_categories_with_labels_and_families(seeded, client_as):
    response = client_as("citoyen").get("/reports/categories")
    assert response.status_code == 200, response.text
    items = response.json()["items"]

    assert [item["key"] for item in items] == EXPECTED_KEYS
    assert tuple(EXPECTED_KEYS) == CATEGORY_KEYS
    for item in items:
        assert item["label"]
        assert item["famille_irap"]
        assert isinstance(item["ids_exemple"], list)


def test_the_mapping_of_the_report(seeded, client_as):
    items = {item["key"]: item for item in client_as("citoyen").get("/reports/categories").json()["items"]}
    assert items["obstacles"]["ids_exemple"] == [41, 42, 45, 46]
    assert 71 in items["nids_de_poule"]["ids_exemple"]
    assert items["autre_danger"]["ids_exemple"] == []
    assert "Road condition" in items["nids_de_poule"]["famille_irap"]


def test_privacy_notice(seeded, client_as):
    response = client_as("citoyen").get("/reports/notice")
    assert response.status_code == 200, response.text
    body = response.json()
    assert "2004-63" in body["loi"]
    assert "visages" in body["avertissement_photos"]
    assert "plaques" in body["avertissement_photos"]
    assert "consentement" in body["consentement"].lower()
    assert "minimales" in body["donnees_minimales"]
