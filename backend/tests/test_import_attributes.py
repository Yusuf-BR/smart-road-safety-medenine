"""CA-07: admin import of segment attributes, source-labelled and validated."""

import hashlib

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import (
    Etoiles,
    Historique,
    Route,
    Segment,
    SegmentAttribut,
    SourceDonnee,
)

ATTRIBUTE_HEADER = (
    "segment_code,obstacle_lateral_lt5m,courbe_vitesse_gt80,accotement_non_revetu,"
    "glissiere_queue_de_carpe,carrefour_T_tag_droite,traversee_pieton_m,"
    "pieton_sans_trottoir_gt40,zone_urbaine_etroite,marquage_degrade,"
    "passage_pieton_non_eclaire,route_3_voies_illisible,"
    "densite_accidents_fsi_km_an,risque_collectif"
)

VALID_ROW = (
    "RN19-5000,true,false,false,false,false,12.5,false,false,true,false,false,4.2,0.6"
)

SOURCE = {
    "source_nom": "DEMO – attributs importés",
    "source_date": "2026-12-11",
    "source_version": "1.0",
}


def _csv(rows: list[str]) -> bytes:
    return ("\n".join([ATTRIBUTE_HEADER, *rows]) + "\n").encode("utf-8")


def _post(client, content: bytes, filename: str = "attributes.csv", **overrides):
    return client.post(
        "/import/segment-attributes",
        data={**SOURCE, **overrides},
        files={"file": (filename, content, "application/octet-stream")},
    )


def _star_checksum(session) -> str:
    rows = session.execute(
        select(
            Etoiles.id,
            Etoiles.segment_id,
            Etoiles.usager,
            Etoiles.nombre_etoiles,
            Etoiles.periode,
        ).order_by(Etoiles.id)
    ).all()
    return hashlib.sha256(
        repr([tuple(row) for row in rows]).encode("utf-8")
    ).hexdigest()


def _speed_checksum(session) -> str:
    rows = session.execute(
        select(Segment.id, Segment.vitesse_limite, Segment.vitesse_v85).order_by(
            Segment.id
        )
    ).all()
    return hashlib.sha256(
        repr([tuple(row) for row in rows]).encode("utf-8")
    ).hexdigest()


def test_roles(seeded, client_as):
    content = _csv([VALID_ROW])
    assert _post(TestClient(app), content).status_code == 401
    assert _post(client_as("citoyen"), content).status_code == 403
    assert _post(client_as("responsable"), content).status_code == 403
    assert _post(client_as("admin"), content).status_code == 200


def test_csv_import_updates_an_existing_segment(seeded, client_as, session):
    response = _post(client_as("admin"), _csv([VALID_ROW]))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["updated"] == 1
    assert body["inserted"] == 0
    assert body["rejected"] == 0
    assert body["valid_ratio"] == 1.0
    assert body["recompute_required"] is True

    session.expire_all()
    segment_id = session.scalar(select(Segment.id).where(Segment.code == "RN19-5000"))
    attribution = session.get(SegmentAttribut, segment_id)
    assert attribution.obstacle_lateral_lt5m is True
    assert attribution.traversee_pieton_m == 12.5
    assert attribution.marquage_degrade is True
    assert attribution.densite_accidents_fsi_km_an == 4.2
    assert attribution.risque_collectif == 0.6
    assert attribution.source_id == body["source_id"]

    history = session.scalars(
        select(Historique).where(Historique.entite == "import_attributs")
    ).all()
    assert len(history) == 1
    assert history[0].utilisateur_id is not None


def test_csv_import_inserts_attributes_for_a_new_segment(seeded, client_as, session):
    route = session.scalars(select(Route).where(Route.code == "RN19")).one()
    source = session.scalars(select(SourceDonnee)).first()
    segment = Segment(
        code="RN19-ATTR",
        route_id=route.id,
        pk_debut=950000,
        pk_fin=950100,
        longueur=100.0,
        geometrie="SRID=4326;LINESTRING(10.45 33.0, 10.45 33.0009)",
        vitesse_limite=90,
        vitesse_v85=96,
        segmente_100m=True,
        source_id=source.id,
    )
    session.add(segment)
    session.flush()

    row = VALID_ROW.replace("RN19-5000", "RN19-ATTR")
    response = _post(client_as("admin"), _csv([row]))
    assert response.status_code == 200, response.text
    assert response.json()["inserted"] == 1

    session.expire_all()
    attribution = session.get(SegmentAttribut, segment.id)
    assert attribution is not None
    assert attribution.obstacle_lateral_lt5m is True
    assert attribution.traversee_pieton_m == 12.5


def test_geojson_import(seeded, client_as, session):
    import json

    payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": None,
                "properties": {
                    "segment_code": "RN19-5000",
                    "obstacle_lateral_lt5m": True,
                    "courbe_vitesse_gt80": False,
                    "accotement_non_revetu": False,
                    "glissiere_queue_de_carpe": False,
                    "carrefour_T_tag_droite": False,
                    "traversee_pieton_m": 9.0,
                    "pieton_sans_trottoir_gt40": False,
                    "zone_urbaine_etroite": False,
                    "marquage_degrade": False,
                    "passage_pieton_non_eclaire": False,
                    "route_3_voies_illisible": False,
                    "densite_accidents_fsi_km_an": 2.0,
                    "risque_collectif": 0.4,
                },
            }
        ],
    }
    response = _post(
        client_as("admin"),
        json.dumps(payload).encode("utf-8"),
        filename="attributes.geojson",
    )
    assert response.status_code == 200, response.text
    assert response.json()["updated"] == 1

    session.expire_all()
    segment_id = session.scalar(select(Segment.id).where(Segment.code == "RN19-5000"))
    attribution = session.get(SegmentAttribut, segment_id)
    assert attribution.traversee_pieton_m == 9.0
    assert attribution.densite_accidents_fsi_km_an == 2.0


def test_missing_source_metadata_is_422(seeded, client_as):
    response = client_as("admin").post(
        "/import/segment-attributes",
        data={
            "source_nom": SOURCE["source_nom"],
            "source_date": SOURCE["source_date"],
        },
        files={"file": ("attributes.csv", _csv([VALID_ROW]), "text/csv")},
    )
    assert response.status_code == 422


def test_invalid_rows_are_rejected_with_their_line_number(seeded, client_as, session):
    content = _csv(
        [
            # Line 2: unknown segment.
            VALID_ROW.replace("RN19-5000", "INCONNU-1"),
            # Line 3: invalid boolean.
            VALID_ROW.replace("true", "peut-être", 1),
            # Line 4: valid.
            VALID_ROW,
        ]
    )
    response = _post(client_as("admin"), content)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["rejected"] == 2
    assert body["updated"] == 1
    assert [error["ligne"] for error in body["errors"]] == [2, 3]


def test_missing_column_is_422(seeded, client_as):
    broken = ATTRIBUTE_HEADER.replace(",risque_collectif", "")
    content = (
        broken
        + "\nRN19-5000,true,false,false,false,false,12.5,false,false,true,false,false,4.2\n"
    ).encode("utf-8")
    response = _post(client_as("admin"), content)
    assert response.status_code == 422


def test_stars_and_speeds_are_untouched(seeded, client_as, session):
    stars_before = _star_checksum(session)
    speeds_before = _speed_checksum(session)

    assert _post(client_as("admin"), _csv([VALID_ROW])).status_code == 200

    session.expire_all()
    assert _star_checksum(session) == stars_before
    assert _speed_checksum(session) == speeds_before


def test_import_is_idempotent(seeded, client_as, session):
    client = client_as("admin")
    content = _csv([VALID_ROW])
    first = _post(client, content).json()
    assert first["updated"] == 1
    count_after_first = session.scalar(select(func.count()).select_from(SegmentAttribut))

    second = _post(client, content).json()
    assert second["updated"] == 1
    assert second["inserted"] == 0
    session.expire_all()
    assert session.scalar(select(func.count()).select_from(SegmentAttribut)) == count_after_first
