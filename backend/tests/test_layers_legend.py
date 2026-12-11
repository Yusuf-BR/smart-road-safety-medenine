"""GET /layers: five legends, distinct risk layers, stored-score classes (Prompt 05)."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.classification import CLASSES

EXPECTED_LAYERS = {
    "etoiles_occupant",
    "densite_risque",
    "risque_collectif",
    "vitesse_v85",
    "score_risque",
    "signalements",
    "interventions",
}


def _layers(client) -> dict[str, dict]:
    response = client.get("/layers")
    assert response.status_code == 200, response.text
    body = response.json()
    return {item["id"]: item for item in body["items"]}


def test_requires_a_token(seeded):
    assert TestClient(app).get("/layers").status_code == 401


def test_citoyen_gets_the_seven_layers(seeded, client_as):
    layers = _layers(client_as("citoyen"))
    assert set(layers) == EXPECTED_LAYERS
    for layer in layers.values():
        assert layer["nom"]
        assert layer["description"]
        assert layer["message_usage"]
        assert layer["source"]["nom"]


def test_every_legend_has_five_colour_items(seeded, client_as):
    layers = _layers(client_as("citoyen"))
    for layer in layers.values():
        legend = layer["legend"]
        assert len(legend) == 5, layer["id"]
        assert [item["classe_index"] for item in legend] == [1, 2, 3, 4, 5]
        for item in legend:
            assert item["color"].startswith("#")
            assert item["label"]
            assert item["meaning"]


def test_infrastructure_and_collective_layers_are_distinct(seeded, client_as):
    """CR-06: two separate layers, two legends and two messages."""
    layers = _layers(client_as("citoyen"))
    density = layers["densite_risque"]
    collective = layers["risque_collectif"]
    assert density["message_usage"] != collective["message_usage"]
    assert density["legend"] != collective["legend"]
    assert density["description"] != collective["description"]


def test_report_and_intervention_layers_are_distinct(seeded, client_as):
    """CA-09: reports and interventions are their own layers."""
    layers = _layers(client_as("citoyen"))
    reports = layers["signalements"]
    interventions = layers["interventions"]
    assert reports["message_usage"] != interventions["message_usage"]
    assert reports["legend"] != interventions["legend"]
    assert reports["source"]["nom"]
    assert interventions["source"]["nom"]


def test_star_legend_follows_decision_d13(seeded, client_as):
    """Black = 1 star ... green = 5 stars, imported from VIDA (CR-02)."""
    legend = _layers(client_as("citoyen"))["etoiles_occupant"]["legend"]
    by_index = {item["classe_index"]: item for item in legend}
    assert by_index[1]["label"] == "5 étoiles"
    assert by_index[1]["color"] == "#2E9E4F"
    assert by_index[5]["label"] == "1 étoile"
    assert by_index[5]["color"] == "#111111"
    assert all("VIDA" in item["meaning"] for item in legend)


def test_score_legend_uses_the_five_official_classes(seeded, client_as):
    legend = _layers(client_as("citoyen"))["score_risque"]["legend"]
    assert [item["color"] for item in legend] == [meta["color"] for meta in CLASSES]
    assert [item["label"] for item in legend] == [meta["label"] for meta in CLASSES]


def test_score_layer_returns_classes_from_stored_scores(seeded, client_as):
    client = client_as("responsable")
    assert client.post("/risk/recompute").status_code == 200
    features = client.get("/segments", params={"layer": "score_risque"}).json()["features"]
    assert features
    for feature in features:
        props = feature["properties"]
        index = props["classe"]
        assert index in (1, 2, 3, 4, 5)
        assert props["color"] == CLASSES[index - 1]["color"]
        assert props["classe_label"] == CLASSES[index - 1]["label"]
