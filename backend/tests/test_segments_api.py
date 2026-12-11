"""GET /segments: GeoJSON, filters, properties, retained speed and timing (Prompt 05)."""

import time

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Route, Segment

REQUIRED_PROPERTIES = {
    "id",
    "route_code",
    "pk_debut",
    "pk_fin",
    "longueur_m",
    "vitesse_limite",
    "v85",
    "vitesse_retenue",
    "segmente_100m",
    "value",
    "classe",
    "classe_label",
    "color",
    "source",
}


def _features(client, **params) -> list[dict]:
    response = client.get("/segments", params=params)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["type"] == "FeatureCollection"
    return body["features"]


def test_segments_requires_a_token(seeded):
    assert TestClient(app).get("/segments").status_code == 401


def test_citoyen_gets_a_valid_geojson_collection(seeded, client_as):
    features = _features(client_as("citoyen"), layer="vitesse_v85")
    assert len(features) == 641
    first = features[0]
    assert first["type"] == "Feature"
    assert first["geometry"]["type"] == "LineString"
    assert len(first["geometry"]["coordinates"]) >= 2


def test_properties_are_present(seeded, client_as):
    feature = _features(client_as("citoyen"), layer="vitesse_v85")[0]
    assert REQUIRED_PROPERTIES <= set(feature["properties"])
    assert isinstance(feature["properties"]["source"], dict)


def test_retained_speed_is_max_of_limit_and_v85(seeded, client_as):
    features = _features(client_as("citoyen"), layer="vitesse_v85", limit=2000)
    for feature in features:
        props = feature["properties"]
        assert props["vitesse_retenue"] == max(props["vitesse_limite"], props["v85"])


def test_route_filter(seeded, client_as, session):
    expected = session.scalar(
        select(func.count())
        .select_from(Segment)
        .join(Route, Route.id == Segment.route_id)
        .where(Route.code == "RN1")
    )
    features = _features(client_as("citoyen"), layer="vitesse_v85", route="RN1")
    assert len(features) == expected
    assert all(feature["properties"]["route_code"] == "RN1" for feature in features)


def test_classe_filter_matches_the_unfiltered_distribution(seeded, client_as):
    client = client_as("citoyen")
    full = _features(client, layer="vitesse_v85")
    expected = [f for f in full if f["properties"]["classe"] == 2]
    filtered = _features(client, layer="vitesse_v85", classe=2)
    assert len(filtered) == len(expected)
    assert all(f["properties"]["classe"] == 2 for f in filtered)


def test_bbox_filter(seeded, client_as):
    client = client_as("citoyen")
    everything = _features(client, layer="vitesse_v85", bbox="10.0,32.9,11.2,33.9")
    assert len(everything) == 641
    tight = _features(
        client, layer="vitesse_v85", bbox="10.45,33.30,10.51,33.40"
    )
    assert 0 < len(tight) < 641


def test_limit_and_offset(seeded, client_as):
    client = client_as("citoyen")
    page = _features(client, layer="vitesse_v85", limit=5, offset=5)
    assert len(page) == 5
    all_features = _features(client, layer="vitesse_v85")
    assert page[0]["properties"]["id"] == all_features[5]["properties"]["id"]


def test_invalid_layer_is_422(seeded, client_as):
    response = client_as("citoyen").get("/segments", params={"layer": "nope"})
    assert response.status_code == 422


def test_invalid_bbox_is_422(seeded, client_as):
    response = client_as("citoyen").get(
        "/segments", params={"bbox": "1,2,3"}
    )
    assert response.status_code == 422


def test_score_layer_is_non_calcule_before_recompute(seeded, client_as):
    features = _features(client_as("citoyen"), layer="score_risque")
    assert features
    assert all(f["properties"]["classe"] == "non_calcule" for f in features)
    assert all(f["properties"]["color"] is None for f in features)


def test_score_layer_uses_stored_scores_after_recompute(seeded, client_as):
    responsable = client_as("responsable")
    assert responsable.post("/risk/recompute").status_code == 200
    features = _features(responsable, layer="score_risque")
    assert features
    for feature in features:
        props = feature["properties"]
        assert props["classe"] in (1, 2, 3, 4, 5)
        assert props["color"].startswith("#")
        assert 0 <= props["value"] <= 100


def test_full_collection_is_fast_enough(seeded, client_as):
    client = client_as("citoyen")
    start = time.perf_counter()
    features = _features(client, layer="score_risque")
    elapsed = time.perf_counter() - start
    assert len(features) == 641
    assert elapsed < 2.0, f"{elapsed:.3f}s"
