"""Schema checks: tables, WGS84 geometry, GiST index."""

from app.core.db import engine
from sqlalchemy import text

EXPECTED_TABLES = {
    "utilisateur",
    "route",
    "segment",
    "segment_attribut",
    "etoiles",
    "accident_agrege",
    "risque",
    "signalement",
    "contre_mesure",
    "recommandation",
    "intervention",
    "parametre",
    "source_donnee",
    "historique",
    "plan_reference_irap",
}


def _rows(sql: str, **params) -> list:
    with engine.connect() as connection:
        return list(connection.execute(text(sql), params).all())


def test_all_tables_exist():
    names = {
        row[0]
        for row in _rows(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        )
    }
    assert EXPECTED_TABLES.issubset(names)


def test_segment_geometry_is_linestring_4326():
    geometry = _rows(
        "SELECT type, srid FROM geometry_columns WHERE f_table_name = 'segment'"
    )
    assert len(geometry) == 1
    geometry_type, srid = geometry[0]
    assert geometry_type.upper() == "LINESTRING"
    assert srid == 4326


def test_signalement_point_is_4326():
    geometry = _rows(
        "SELECT type, srid FROM geometry_columns WHERE f_table_name = 'signalement'"
    )
    assert len(geometry) == 1
    geometry_type, srid = geometry[0]
    assert geometry_type.upper() == "POINT"
    assert srid == 4326


def test_gist_index_on_segment_geometry():
    index_definitions = [
        row[0]
        for row in _rows("SELECT indexdef FROM pg_indexes WHERE tablename = 'segment'")
    ]
    assert any(
        "using gist" in definition.lower() and "geometrie" in definition.lower()
        for definition in index_definitions
    ), index_definitions
