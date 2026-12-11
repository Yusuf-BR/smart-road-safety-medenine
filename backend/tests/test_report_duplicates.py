"""Duplicate detection: same category, 25 m, 7 days, rejected ignored (SC-09)."""

from datetime import datetime, timezone

from tests.report_helpers import (
    fix_clock,
    offset_lat,
    post_report,
    segment_midpoint,
    set_parameter,
)

DAY_ONE = datetime(2026, 1, 10, 12, 0, tzinfo=timezone.utc)


def test_duplicate_rules(seeded, session, client_as, monkeypatch):
    set_parameter(session, "signalements_max_par_jour", "100")
    fix_clock(monkeypatch, DAY_ONE)
    client = client_as("citoyen")
    lon1, lat1 = segment_midpoint(session, "RN19-5000")
    lon2, lat2 = segment_midpoint(session, "RN19-6000")

    first = post_report(client, lat1, lon1, categorie="obstacles").json()
    assert first["doublon_de_id"] is None

    # Same category, 10 m away -> flagged as a duplicate of the first report.
    ten_metres = post_report(client, offset_lat(lat1, 10), lon1, categorie="obstacles").json()
    assert ten_metres["doublon_de_id"] == first["id"]

    # Different category, 10 m away -> not a duplicate.
    other_category = post_report(client, offset_lat(lat1, 10), lon1, categorie="eclairage").json()
    assert other_category["doublon_de_id"] is None

    # Same category but 30 m from the only nearby report -> not a duplicate.
    anchor = post_report(client, lat2, lon2, categorie="obstacles").json()
    assert anchor["doublon_de_id"] is None
    thirty_metres = post_report(client, offset_lat(lat2, 30), lon2, categorie="obstacles").json()
    assert thirty_metres["doublon_de_id"] is None

    # A rejected report is ignored by the duplicate check.
    rejected = post_report(client, lat2, lon2, categorie="signalisation").json()
    assert (
        client_as("responsable")
        .patch(
            f"/reports/{rejected['id']}/status",
            json={"statut": "rejete", "motif": "Non pertinent."},
        )
        .status_code
        == 200
    )
    after_rejection = post_report(client, lat2, lon2, categorie="signalisation").json()
    assert after_rejection["doublon_de_id"] is None

    # Older than seven days -> not a duplicate any more.
    fix_clock(monkeypatch, datetime(2026, 1, 18, 12, 0, tzinfo=timezone.utc))
    old = post_report(client, lat1, lon1, categorie="obstacles").json()
    assert old["doublon_de_id"] is None
