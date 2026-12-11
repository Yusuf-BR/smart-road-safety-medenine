"""POST /reports: creation, validation of the form and the attached segment."""

from app.main import app
from fastapi.testclient import TestClient

from tests.report_helpers import post_report, segment_midpoint


def test_requires_a_token(seeded, session):
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = TestClient(app).post(
        "/reports",
        data={
            "categorie": "obstacles",
            "description": "Un obstacle sur la chaussée.",
            "latitude": lat,
            "longitude": lon,
            "consentement": "true",
        },
    )
    assert response.status_code == 401


def test_success_attaches_the_nearest_segment(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = post_report(client_as("citoyen"), lat, lon)
    assert response.status_code == 201, response.text
    body = response.json()

    assert body["id"] > 0
    assert body["segment_code"] == "RN19-5000"
    assert body["route"] == "RN19"
    assert body["statut"] == "en_attente"
    assert body["doublon_de_id"] is None
    assert body["has_photo"] is False
    assert body["distance_rattachement_m"] == 0.0
    assert abs(body["point"]["lon"] - lon) < 1e-6
    assert abs(body["point"]["lat"] - lat) < 1e-6


def test_bad_category_is_422(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = post_report(client_as("citoyen"), lat, lon, categorie="inconnue")
    assert response.status_code == 422


def test_bad_coordinates_are_422(seeded, client_as):
    response = post_report(client_as("citoyen"), 33.0, 50.0)
    assert response.status_code == 422
    assert "Médenine" in response.json()["detail"]


def test_description_bounds(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    client = client_as("citoyen")
    assert post_report(client, lat, lon, description="abcd").status_code == 422
    assert post_report(client, lat, lon, description="x" * 1001).status_code == 422


def test_consent_is_mandatory(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    client = client_as("citoyen")
    assert post_report(client, lat, lon, consentement=False).status_code == 422
    missing = client.post(
        "/reports",
        data={
            "categorie": "obstacles",
            "description": "Un obstacle sur la chaussée.",
            "latitude": lat,
            "longitude": lon,
        },
    )
    assert missing.status_code == 422
