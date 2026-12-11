"""Validated reports create exactly one alert; resolution closes it (SC-11)."""

from app.main import app
from app.models import AlerteSegment
from app.services.report_categories import get_family
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tests.report_helpers import post_report, segment_midpoint


def _create(client, session, categorie: str = "danger_pieton") -> dict:
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = post_report(client, lat, lon, categorie=categorie)
    assert response.status_code == 201, response.text
    return response.json()


def _alert_count(session, report_id: int) -> int:
    session.expire_all()
    return session.scalar(
        select(func.count())
        .select_from(AlerteSegment)
        .where(AlerteSegment.signalement_id == report_id)
    ) or 0


def test_validation_creates_one_alert_with_the_right_family(seeded, session, client_as):
    report = _create(client_as("citoyen"), session, "danger_pieton")
    validated = client_as("responsable").patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    )
    assert validated.status_code == 200, validated.text

    session.expire_all()
    alerts = session.scalars(
        select(AlerteSegment).where(AlerteSegment.signalement_id == report["id"])
    ).all()
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.famille_irap == get_family("danger_pieton")
    assert alert.statut == "active"
    assert alert.segment_id == report["segment_id"]


def test_repeating_validation_does_not_duplicate_the_alert(seeded, session, client_as):
    report = _create(client_as("citoyen"), session)
    responsable = client_as("responsable")
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    ).status_code == 409
    assert _alert_count(session, report["id"]) == 1


def test_rejection_creates_no_alert(seeded, session, client_as):
    report = _create(client_as("citoyen"), session)
    assert (
        client_as("responsable")
        .patch(
            f"/reports/{report['id']}/status",
            json={"statut": "rejete", "motif": "Non pertinent."},
        )
        .status_code
        == 200
    )
    assert _alert_count(session, report["id"]) == 0


def test_resolution_sets_the_alert_to_traitee(seeded, session, client_as):
    report = _create(client_as("citoyen"), session)
    responsable = client_as("responsable")
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "en_cours"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "resolu"}
    ).status_code == 200

    session.expire_all()
    alert = session.scalars(
        select(AlerteSegment).where(AlerteSegment.signalement_id == report["id"])
    ).one()
    assert alert.statut == "traitee"


def test_alerts_endpoint_roles_and_filters(seeded, session, client_as):
    report = _create(client_as("citoyen"), session, "obstacles")
    assert (
        client_as("responsable")
        .patch(f"/reports/{report['id']}/status", json={"statut": "valide"})
        .status_code
        == 200
    )

    assert TestClient(app).get("/alerts").status_code == 401
    assert client_as("citoyen").get("/alerts").status_code == 403
    assert client_as("admin").get("/alerts").status_code == 200

    body = client_as("responsable").get(
        "/alerts", params={"segment_id": report["segment_id"], "statut": "active"}
    ).json()
    assert body["total"] >= 1
    assert any(item["signalement_id"] == report["id"] for item in body["items"])
    assert all(item["statut"] == "active" for item in body["items"])
