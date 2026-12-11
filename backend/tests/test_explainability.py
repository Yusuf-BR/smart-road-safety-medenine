"""100 % explainability: every factor and the mention are returned (AR-09)."""

from sqlalchemy import select

from app.models import Segment


def test_detail_contains_every_factor_field_and_the_mention(seeded, client_as, session):
    client = client_as("responsable")
    assert client.post("/risk/recompute").status_code == 200

    segment_id = session.scalar(select(Segment.id).order_by(Segment.id))
    response = client.get(f"/risk/segments/{segment_id}")
    assert response.status_code == 200
    body = response.json()

    assert body["mention"] == "indicateur d'aide à la décision, non une probabilité d'accident"
    assert body["version_formule"]
    assert len(body["facteurs"]) == 6

    required = {
        "key",
        "libelle",
        "poids_nominal",
        "poids_effectif",
        "valeur_brute",
        "valeur_normalisee",
        "contribution",
        "statut",
    }
    for factor in body["facteurs"]:
        assert required <= set(factor)
        assert factor["statut"] in {"utilise", "manquant"}
        assert factor["poids_nominal"] >= 0
        assert factor["contribution"] >= 0

    assert body["classe"] in {"vert", "jaune", "orange", "rouge", "noir"}
    assert body["classe_label"]
    assert body["color"].startswith("#")


def test_every_item_of_the_list_is_explainable_through_its_detail(
    seeded, client_as, session
):
    client = client_as("responsable")
    client.post("/risk/recompute")
    items = client.get("/risk/segments", params={"limit": 3}).json()["items"]
    for item in items:
        detail = client.get(f"/risk/segments/{item['segment_id']}").json()
        assert detail["score"] == item["score"]
        assert detail["mention"]
        assert len(detail["facteurs"]) == 6
