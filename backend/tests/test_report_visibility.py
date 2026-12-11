"""Report visibility: owner, staff and the 404-no-enumeration rule (SC-07)."""

from fastapi.testclient import TestClient

from app.main import app
from tests.report_helpers import post_report, segment_midpoint


def test_owner_sees_only_own_report_and_others_get_404(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    report = post_report(owner, lat, lon).json()

    assert owner.get(f"/reports/{report['id']}").status_code == 200
    assert client_as("citoyen").get(f"/reports/{report['id']}").status_code == 404
    assert TestClient(app).get(f"/reports/{report['id']}").status_code == 401


def test_mine_returns_only_my_reports(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    report = post_report(owner, lat, lon).json()

    mine = owner.get("/reports/mine").json()
    assert mine["total"] == 1
    assert mine["items"][0]["id"] == report["id"]

    other = client_as("citoyen").get("/reports/mine").json()
    assert other["total"] == 0


def test_full_list_is_responsable_only(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), lat, lon).json()

    assert TestClient(app).get("/reports").status_code == 401
    assert client_as("citoyen").get("/reports").status_code == 403
    assert client_as("admin").get("/reports").status_code == 403

    body = client_as("responsable").get("/reports").json()
    assert body["total"] >= 1
    assert any(item["id"] == report["id"] for item in body["items"])


def test_staff_can_read_any_report(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), lat, lon).json()
    assert client_as("responsable").get(f"/reports/{report['id']}").status_code == 200
    assert client_as("admin").get(f"/reports/{report['id']}").status_code == 200


def test_mine_can_filter_by_status(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    owner = client_as("citoyen")
    report = post_report(owner, lat, lon).json()
    assert (
        client_as("responsable")
        .patch(f"/reports/{report['id']}/status", json={"statut": "valide"})
        .status_code
        == 200
    )

    validated = owner.get("/reports/mine", params={"statut": "valide"}).json()
    assert validated["total"] == 1
    pending = owner.get("/reports/mine", params={"statut": "en_attente"}).json()
    assert pending["total"] == 0
