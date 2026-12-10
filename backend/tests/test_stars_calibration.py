"""Star calibration (CR-02): imported demo rows, within 2 points of the targets."""

from sqlalchemy import text

from app.seed import constants as C

TOLERANCE_POINTS = 2.0


def _distribution(session, periode: str) -> dict[int, float]:
    rows = session.execute(
        text(
            """
            SELECT e.nombre_etoiles, count(*)
            FROM etoiles e
            JOIN segment s ON s.id = e.segment_id
            JOIN route r ON r.id = s.route_id
            WHERE r.code = 'RN1' AND e.usager = 'occupant' AND e.periode = :periode
            GROUP BY e.nombre_etoiles
            """
        ),
        {"periode": periode},
    ).all()
    total = sum(count for _, count in rows)
    assert total > 0
    return {stars: count * 100 / total for stars, count in rows}


def test_rn1_occupant_before_matches_targets(seeded):
    distribution = _distribution(seeded, "avant")
    for stars, target in C.RN1_OCCUPANT_TARGETS["avant"].items():
        assert abs(distribution.get(stars, 0.0) - target) <= TOLERANCE_POINTS, stars


def test_rn1_occupant_after_matches_targets(seeded):
    distribution = _distribution(seeded, "apres")
    for stars, target in C.RN1_OCCUPANT_TARGETS["apres"].items():
        assert abs(distribution.get(stars, 0.0) - target) <= TOLERANCE_POINTS, stars


def test_stars_are_imported_rows_only(seeded):
    rows = seeded.execute(
        text("SELECT DISTINCT source FROM etoiles")
    ).scalars().all()
    assert rows == ["DEMO – calibré sur iRAP/ONSR 2022"]


def test_tejra_zone_is_flagged(seeded):
    count = seeded.execute(
        text(
            """
            SELECT count(*) FROM segment_attribut a
            JOIN segment s ON s.id = a.segment_id
            WHERE a.route_3_voies_illisible
              AND s.pk_debut >= 467400 AND s.pk_debut < 468400
            """
        )
    ).scalar_one()
    assert count == 10


def test_forty_one_fish_tail_guardrails_on_rn1(seeded):
    count = seeded.execute(
        text(
            """
            SELECT count(*) FROM segment_attribut a
            JOIN segment s ON s.id = a.segment_id
            JOIN route r ON r.id = s.route_id
            WHERE a.glissiere_queue_de_carpe AND r.code = 'RN1'
            """
        )
    ).scalar_one()
    assert count == C.FISH_TAIL_GUARDRAILS_ON_RN1
