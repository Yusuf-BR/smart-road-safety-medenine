"""Segmentation checks (CR-01): 100 m segments, contiguous, stable codes."""

from sqlalchemy import text

CODED_ROUTES = {"RN1", "RN19", "RL941"}
EXPECTED_CODED_SEGMENTS = 569

# The only allowed gap: between the two RN1 PK ranges of the report.
ALLOWED_GAP = ("RN1", 476700, 482600)


def _coded_segments(session):
    return session.execute(
        text(
            """
            SELECT r.code AS route, s.code, s.pk_debut, s.pk_fin,
                   s.longueur, ST_Length(s.geometrie::geography) AS length_m
            FROM segment s
            JOIN route r ON r.id = s.route_id
            WHERE s.segmente_100m
            ORDER BY r.code, s.pk_debut
            """
        )
    ).all()


def test_coded_segment_count(seeded):
    rows = _coded_segments(seeded)
    assert len(rows) == EXPECTED_CODED_SEGMENTS
    assert {row.route for row in rows} == CODED_ROUTES


def test_every_coded_segment_is_100_m(seeded):
    for row in _coded_segments(seeded):
        assert 98 <= row.length_m <= 102, (row.code, row.length_m)
        assert row.longueur == 100.0
        assert row.pk_fin - row.pk_debut == 100


def test_coded_segments_are_contiguous(seeded):
    rows = _coded_segments(seeded)
    previous = None
    for row in rows:
        if previous is not None and previous.route == row.route:
            if row.pk_debut != previous.pk_fin:
                assert (
                    previous.route,
                    previous.pk_fin,
                    row.pk_debut,
                ) == ALLOWED_GAP, (previous.code, row.code)
        previous = row


def test_codes_are_stable(seeded):
    rows = _coded_segments(seeded)
    for row in rows:
        assert row.code == f"{row.route}-{row.pk_debut}"


def test_coarse_routes_are_not_segmented_at_100_m(seeded):
    rows = seeded.execute(
        text(
            """
            SELECT r.code, count(*), min(s.longueur), max(s.longueur)
            FROM segment s
            JOIN route r ON r.id = s.route_id
            WHERE NOT s.segmente_100m
            GROUP BY r.code
            ORDER BY r.code
            """
        )
    ).all()
    assert {row[0] for row in rows} == {"RR108", "RR117", "RR118"}
    for _, count, min_length, max_length in rows:
        assert count > 0
        assert min_length == 1000.0
        assert max_length == 1000.0
