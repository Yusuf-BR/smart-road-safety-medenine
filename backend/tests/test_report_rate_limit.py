"""Daily report limit for citizens, staff exempt, next day resets (SC-10)."""

from datetime import datetime, timezone

from tests.report_helpers import fix_clock, post_report, segment_midpoint

DAY_ONE = datetime(2026, 2, 3, 9, 0, tzinfo=timezone.utc)
DAY_TWO = datetime(2026, 2, 4, 9, 0, tzinfo=timezone.utc)


def test_sixth_report_of_the_day_is_429_then_next_day_works(
    seeded, session, client_as, monkeypatch
):
    fix_clock(monkeypatch, DAY_ONE)
    client = client_as("citoyen")
    lon, lat = segment_midpoint(session, "RN19-5000")

    for _ in range(5):
        response = post_report(client, lat, lon)
        assert response.status_code == 201, response.text

    blocked = post_report(client, lat, lon)
    assert blocked.status_code == 429, blocked.text
    assert "Limite" in blocked.json()["detail"]

    fix_clock(monkeypatch, DAY_TWO)
    allowed = post_report(client, lat, lon)
    assert allowed.status_code == 201, allowed.text


def test_staff_are_exempt_from_the_daily_limit(seeded, session, client_as):
    client = client_as("responsable")
    lon, lat = segment_midpoint(session, "RN19-5000")
    for _ in range(6):
        response = post_report(client, lat, lon)
        assert response.status_code == 201, response.text
