"""Nearest-segment attachment and the versioned distance limit (SC-04, CR-01)."""

from tests.report_helpers import offset_lon, post_report, segment_midpoint, set_parameter


def test_a_point_on_a_segment_attaches_to_it(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    body = post_report(client_as("citoyen"), lat, lon).json()
    assert body["segment_code"] == "RN19-5000"
    assert body["distance_rattachement_m"] < 1.0


def test_a_point_beyond_the_limit_is_422_with_the_distance(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    response = post_report(client_as("citoyen"), lat, offset_lon(lon, lat, 150))
    assert response.status_code == 422, response.text
    detail = response.json()["detail"]
    assert "distance" in detail.lower()
    assert "100" in detail


def test_the_parameter_changes_the_behaviour(seeded, session, client_as):
    lon, lat = segment_midpoint(session, "RN19-5000")
    set_parameter(session, "distance_max_rattachement_m", "500")
    response = post_report(client_as("citoyen"), lat, offset_lon(lon, lat, 150))
    assert response.status_code == 201, response.text
    assert response.json()["distance_rattachement_m"] >= 100


def test_a_point_outside_the_governorate_is_422(seeded, client_as):
    response = post_report(client_as("citoyen"), 33.0, 50.0)
    assert response.status_code == 422
    assert "Médenine" in response.json()["detail"]
