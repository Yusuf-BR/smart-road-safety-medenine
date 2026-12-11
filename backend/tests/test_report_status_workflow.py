"""Report status workflow: legal transitions, roles and rejection motif (SC-05/06)."""

from app.main import app
from fastapi.testclient import TestClient

from tests.report_helpers import post_report, segment_midpoint


def _new_report(client, session, code: str = "RN19-5000") -> int:
    lon, lat = segment_midpoint(session, code)
    response = post_report(client, lat, lon)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_only_a_responsable_may_change_the_status(seeded, session, client_as):
    report_id = _new_report(client_as("citoyen"), session)
    payload = {"statut": "valide"}
    assert TestClient(app).patch(f"/reports/{report_id}/status", json=payload).status_code == 401
    assert client_as("citoyen").patch(f"/reports/{report_id}/status", json=payload).status_code == 403
    assert client_as("admin").patch(f"/reports/{report_id}/status", json=payload).status_code == 403
    assert (
        client_as("responsable").patch(f"/reports/{report_id}/status", json=payload).status_code
        == 200
    )


def test_unknown_status_is_422(seeded, session, client_as):
    report_id = _new_report(client_as("citoyen"), session)
    response = client_as("responsable").patch(
        f"/reports/{report_id}/status", json={"statut": "terminee"}
    )
    assert response.status_code == 422


def test_illegal_transitions_are_409(seeded, session, client_as):
    report_id = _new_report(client_as("citoyen"), session)
    response = client_as("responsable").patch(
        f"/reports/{report_id}/status", json={"statut": "en_cours"}
    )
    assert response.status_code == 409


def test_rejection_needs_a_motif_and_is_terminal(seeded, session, client_as):
    report_id = _new_report(client_as("citoyen"), session)
    responsable = client_as("responsable")

    missing = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "rejete"}
    )
    assert missing.status_code == 422

    rejected = responsable.patch(
        f"/reports/{report_id}/status",
        json={"statut": "rejete", "motif": "Signalement non pertinent."},
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["statut"] == "rejete"
    assert rejected.json()["motif_rejet"] == "Signalement non pertinent."

    # Rejected is terminal.
    after = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "valide"}
    )
    assert after.status_code == 409


def test_full_legal_flow(seeded, session, client_as):
    report_id = _new_report(client_as("citoyen"), session)
    responsable = client_as("responsable")

    validated = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "valide"}
    )
    assert validated.status_code == 200, validated.text
    assert validated.json()["statut"] == "valide"
    assert validated.json()["valide_par"] is not None

    in_progress = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "en_cours"}
    )
    assert in_progress.status_code == 200, in_progress.text

    resolved = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "resolu"}
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["statut"] == "resolu"

    after = responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "valide"}
    )
    assert after.status_code == 409
