"""POST /import/segments: CSV/GeoJSON, validation, upsert, CR-09, CR-02/CR-14."""

import hashlib

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Etoiles, Historique, Segment, SegmentAttribut

CSV_HEADER = (
    "id,route_code,pk_debut,pk_fin,vitesse_limite,v85,"
    "lat_debut,lon_debut,lat_fin,lon_fin"
)

SOURCE = {
    "source_nom": "DEMO – import de test",
    "source_date": "2026-12-11",
    "source_version": "1.0",
}


def _csv(rows: list[str]) -> bytes:
    return ("\n".join([CSV_HEADER, *rows]) + "\n").encode("utf-8")


def _post(client, content: bytes, filename: str, **overrides):
    data = {**SOURCE, **overrides}
    return client.post(
        "/import/segments",
        data=data,
        files={"file": (filename, content, "application/octet-stream")},
    )


def _geojson(
    code: str = "RN19-900002",
    pk_debut: int = 900800,
    pk_fin: int = 900900,
    coords=None,
) -> bytes:
    import json

    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": code,
                    "route_code": "RN19",
                    "pk_debut": pk_debut,
                    "pk_fin": pk_fin,
                    "vitesse_limite": 90,
                    "v85": 96,
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": coords
                    or [[10.45, 33.02], [10.45, 33.0209]],
                },
            }
        ],
    }
    return json.dumps(payload).encode("utf-8")


def _checksum(session, model, columns) -> tuple[int, str]:
    rows = session.execute(select(*columns).order_by(columns[0])).all()
    digest = hashlib.sha256(repr([tuple(row) for row in rows]).encode("utf-8")).hexdigest()
    return len(rows), digest


def test_requires_a_token(seeded):
    response = TestClient(app).post("/import/segments")
    assert response.status_code == 401


def test_only_admin_can_import(seeded, client_as):
    content = _csv(
        ["RN19-900001,RN19,900000,900100,90,96,33.0,10.45,33.0009,10.45"]
    )
    for role in ("citoyen", "responsable"):
        response = _post(client_as(role), content, "import.csv")
        assert response.status_code == 403, role
    assert _post(client_as("admin"), content, "import.csv").status_code == 200


def test_csv_import_success(seeded, client_as, session):
    content = _csv(
        ["RN19-900001,RN19,900000,900100,90,96,33.0,10.45,33.0009,10.45"]
    )
    response = _post(client_as("admin"), content, "import.csv")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["inserted"] == 1
    assert body["updated"] == 0
    assert body["rejected"] == 0
    assert body["errors"] == []
    assert body["valid_ratio"] == 1.0
    assert isinstance(body["source_id"], int)

    session.expire_all()
    segment = session.scalars(
        select(Segment).where(Segment.code == "RN19-900001")
    ).one()
    assert 98.0 <= segment.longueur <= 102.0
    assert segment.segmente_100m is True
    assert segment.vitesse_limite == 90
    assert segment.vitesse_v85 == 96


def test_geojson_import_success(seeded, client_as, session):
    response = _post(client_as("admin"), _geojson(), "import.geojson")
    assert response.status_code == 200, response.text
    assert response.json()["inserted"] == 1
    session.expire_all()
    assert session.scalars(
        select(Segment).where(Segment.code == "RN19-900002")
    ).first() is not None


def test_csv_with_wkt_geometry(seeded, client_as, session):
    header = "id,route_code,pk_debut,pk_fin,vitesse_limite,v85,wkt"
    row = (
        'RN19-900003,RN19,902500,902600,90,96,'
        '"LINESTRING(10.45 33.0, 10.45 33.0009)"'
    )
    content = (header + "\n" + row + "\n").encode("utf-8")
    response = _post(client_as("admin"), content, "import.csv")
    assert response.status_code == 200, response.text
    assert response.json()["inserted"] == 1
    session.expire_all()
    segment = session.scalars(
        select(Segment).where(Segment.code == "RN19-900003")
    ).one()
    assert segment.segmente_100m is True


def test_invalid_source_date_is_422(seeded, client_as):
    content = _csv(
        ["RN19-900004,RN19,902700,902800,90,96,33.0,10.45,33.0009,10.45"]
    )
    response = _post(client_as("admin"), content, "import.csv", source_date="not-a-date")
    assert response.status_code == 422


def test_missing_source_metadata_is_422(seeded, client_as):
    content = _csv(
        ["RN19-900001,RN19,900000,900100,90,96,33.0,10.45,33.0009,10.45"]
    )
    response = client_as("admin").post(
        "/import/segments",
        data={
            "source_nom": SOURCE["source_nom"],
            "source_date": SOURCE["source_date"],
            # source_version is missing
        },
        files={"file": ("import.csv", content, "text/csv")},
    )
    assert response.status_code == 422


def test_invalid_rows_are_rejected_with_their_line_number(seeded, client_as, session):
    content = _csv(
        [
            # Line 2: pk_fin <= pk_debut -> rejected.
            "RN19-900010,RN19,900200,900100,90,96,33.0,10.45,33.0009,10.45",
            # Line 3: valid.
            "RN19-900011,RN19,900300,900400,90,96,33.0,10.45,33.0009,10.45",
        ]
    )
    response = _post(client_as("admin"), content, "import.csv")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["rejected"] == 1
    assert body["inserted"] == 1
    assert body["valid_ratio"] == 0.5
    assert body["errors"][0]["ligne"] == 2
    assert "pk_fin" in body["errors"][0]["raison"]
    session.expire_all()
    assert session.scalars(
        select(Segment).where(Segment.code == "RN19-900010")
    ).first() is None


def test_outside_bbox_and_unknown_route_are_rejected(seeded, client_as):
    content = _csv(
        [
            # Outside the governorate (latitude 50).
            "RN19-900020,RN19,900500,900600,90,96,50.0,10.45,50.0009,10.45",
            # Unknown route.
            "XX-900021,XX999,900700,900800,90,96,33.0,10.45,33.0009,10.45",
        ]
    )
    body = _post(client_as("admin"), content, "import.csv").json()
    assert body["rejected"] == 2
    reasons = " ".join(error["raison"] for error in body["errors"])
    assert "Médenine" in reasons
    assert "route inconnue" in reasons


def test_upsert_is_idempotent(seeded, client_as, session):
    content = _csv(
        ["RN19-900030,RN19,900900,901000,90,96,33.0,10.45,33.0009,10.45"]
    )
    client = client_as("admin")
    first = _post(client, content, "import.csv").json()
    assert first["inserted"] == 1
    count_after_first = session.scalar(select(func.count()).select_from(Segment))
    second = _post(client, content, "import.csv").json()
    assert second["inserted"] == 0
    assert second["updated"] == 1
    session.expire_all()
    count_after_second = session.scalar(select(func.count()).select_from(Segment))
    assert count_after_second == count_after_first


def test_segmente_100m_is_computed_from_the_measured_length(seeded, client_as, session):
    content = _csv(
        [
            # ~100 m -> true.
            "RN19-900040,RN19,901100,901200,90,96,33.0,10.45,33.0009,10.45",
            # ~500 m -> false.
            "RN19-900041,RN19,901300,901800,90,96,33.1,10.45,33.1045,10.45",
        ]
    )
    body = _post(client_as("admin"), content, "import.csv").json()
    assert body["inserted"] == 2
    session.expire_all()
    short = session.scalars(select(Segment).where(Segment.code == "RN19-900040")).one()
    long = session.scalars(select(Segment).where(Segment.code == "RN19-900041")).one()
    assert short.segmente_100m is True
    assert long.segmente_100m is False


def test_missing_geometry_columns_is_422(seeded, client_as):
    content = (
        "id,route_code,pk_debut,pk_fin,vitesse_limite\n"
        "RN19-900050,RN19,901900,902000,90\n"
    ).encode("utf-8")
    response = _post(client_as("admin"), content, "import.csv")
    assert response.status_code == 422


def test_history_row_is_created(seeded, client_as, session):
    content = _csv(
        ["RN19-900060,RN19,902100,902200,90,96,33.0,10.45,33.0009,10.45"]
    )
    assert _post(client_as("admin"), content, "import.csv").status_code == 200
    session.expire_all()
    rows = session.scalars(
        select(Historique).where(Historique.entite == "import")
    ).all()
    assert len(rows) == 1
    assert rows[0].identifiant.startswith(SOURCE["source_nom"])
    assert rows[0].utilisateur_id is not None


def test_import_never_touches_stars_or_attributes(seeded, client_as, session):
    """CR-02, CR-14: an import changes geometry/speeds only."""
    star_columns = (
        Etoiles.id,
        Etoiles.segment_id,
        Etoiles.usager,
        Etoiles.nombre_etoiles,
        Etoiles.periode,
    )
    attribute_columns = (
        SegmentAttribut.segment_id,
        SegmentAttribut.obstacle_lateral_lt5m,
        SegmentAttribut.densite_accidents_fsi_km_an,
    )
    stars_before = _checksum(session, Etoiles, star_columns)
    attributes_before = _checksum(session, SegmentAttribut, attribute_columns)

    content = _csv(
        ["RN19-900070,RN19,902300,902400,90,96,33.0,10.45,33.0009,10.45"]
    )
    assert _post(client_as("admin"), content, "import.csv").status_code == 200

    session.expire_all()
    assert _checksum(session, Etoiles, star_columns) == stars_before
    assert _checksum(session, SegmentAttribut, attribute_columns) == attributes_before


def test_file_larger_than_5_mb_is_rejected(seeded, client_as):
    content = b"a" * (5 * 1024 * 1024 + 10)
    response = _post(client_as("admin"), content, "import.csv")
    assert response.status_code == 413
