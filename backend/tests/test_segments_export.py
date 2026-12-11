"""CA-11: CSV export of the segment view (GeoJSON is already GET /segments)."""

import csv
import io

from fastapi.testclient import TestClient

from app.main import app
from app.services.csv_utils import neutralise_cell


def test_requires_a_token(seeded):
    assert TestClient(app).get("/segments/export.csv").status_code == 401


def test_export_matches_the_geojson_view(seeded, client_as):
    client = client_as("citoyen")
    collection = client.get("/segments", params={"layer": "vitesse_v85"}).json()
    response = client.get("/segments/export.csv", params={"layer": "vitesse_v85"})

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0][0] == "ID"
    assert len(rows) == len(collection["features"]) + 1
    assert all(len(row) == 14 for row in rows)


def test_export_respects_filters(seeded, client_as):
    client = client_as("citoyen")
    collection = client.get(
        "/segments", params={"layer": "vitesse_v85", "route": "RN1"}
    ).json()
    response = client.get(
        "/segments/export.csv", params={"layer": "vitesse_v85", "route": "RN1"}
    )
    rows = list(csv.reader(io.StringIO(response.text)))
    assert len(rows) == len(collection["features"]) + 1
    assert all(row[1] == "RN1" for row in rows[1:])

    filtered = client.get(
        "/segments", params={"layer": "vitesse_v85", "classe": 1}
    ).json()
    csv_filtered = client.get(
        "/segments/export.csv", params={"layer": "vitesse_v85", "classe": 1}
    )
    assert len(list(csv.reader(io.StringIO(csv_filtered.text)))) == len(
        filtered["features"]
    ) + 1


def test_invalid_layer_and_bbox_are_422(seeded, client_as):
    client = client_as("citoyen")
    assert client.get("/segments/export.csv", params={"layer": "nope"}).status_code == 422
    assert client.get("/segments/export.csv", params={"bbox": "1,2,3"}).status_code == 422


def test_csv_cells_are_injection_safe():
    assert neutralise_cell("=cmd") == "'=cmd"
    assert neutralise_cell("+cmd") == "'+cmd"
    assert neutralise_cell("-cmd") == "'-cmd"
    assert neutralise_cell("@cmd") == "'@cmd"
    assert neutralise_cell("normal") == "normal"
    assert neutralise_cell(None) == ""
