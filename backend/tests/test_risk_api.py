"""Risk API: roles, idempotency, filters, pagination, sane distribution."""

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Risque, Segment


def _all_risks(client, **params) -> list[dict]:
    items: list[dict] = []
    offset = 0
    while True:
        response = client.get(
            "/risk/segments", params={**params, "limit": 100, "offset": offset}
        )
        assert response.status_code == 200, response.text
        body = response.json()
        items.extend(body["items"])
        if len(items) >= body["total"] or not body["items"]:
            return items
        offset += 100


def test_roles_on_recompute(seeded, client_as):
    assert client_as("citoyen").post("/risk/recompute").status_code == 403
    assert TestClient(app).post("/risk/recompute").status_code == 401
    assert client_as("admin").post("/risk/recompute").status_code == 200
    assert client_as("responsable").post("/risk/recompute").status_code == 200


def test_roles_on_list_and_detail(seeded, client_as, session):
    segment_id = session.scalar(select(Segment.id).order_by(Segment.id))
    assert client_as("citoyen").get("/risk/segments").status_code == 403
    assert client_as("citoyen").get(f"/risk/segments/{segment_id}").status_code == 403
    assert TestClient(app).get("/risk/segments").status_code == 401


def test_detail_is_404_before_recompute(seeded, session, client_as):
    segment_id = session.scalar(select(Segment.id).order_by(Segment.id))
    response = client_as("responsable").get(f"/risk/segments/{segment_id}")
    assert response.status_code == 404


def test_recompute_is_idempotent(seeded, client_as, session):
    client = client_as("responsable")
    first = client.post("/risk/recompute")
    second = client.post("/risk/recompute")
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["classes"] == second.json()["classes"]
    segment_count = session.scalar(select(func.count()).select_from(Segment))
    risk_count = session.scalar(select(func.count()).select_from(Risque))
    assert risk_count == segment_count


def test_recompute_response_fields(seeded, client_as):
    body = client_as("responsable").post("/risk/recompute").json()
    assert body["segments"] == 641
    assert body["duration_ms"] >= 0
    assert body["version_formule"]
    assert sum(body["classes"].values()) == body["segments"]


def test_seeded_data_gives_at_least_three_classes(seeded, client_as):
    body = client_as("responsable").post("/risk/recompute").json()
    non_empty = [count for count in body["classes"].values() if count > 0]
    assert len(non_empty) >= 3, body["classes"]


def test_every_score_is_valid(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    items = _all_risks(client)
    assert len(items) == 641
    for item in items:
        assert 0 <= item["score"] <= 100
        assert item["classe"] in {"vert", "jaune", "orange", "rouge", "noir"}
        assert item["color"].startswith("#")


def test_sorted_by_score_descending(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    scores = [item["score"] for item in _all_risks(client)]
    assert scores == sorted(scores, reverse=True)


def test_filters(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    rn1 = _all_risks(client, route="RN1")
    assert rn1 and all(item["route"] == "RN1" for item in rn1)

    red = _all_risks(client, classe="rouge")
    assert all(item["classe"] == "rouge" for item in red)

    full = _all_risks(client, donnees_incompletes=True)
    assert all(item["donnees_incompletes"] for item in full)


def test_pagination(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    response = client.get("/risk/segments", params={"limit": 5, "offset": 5})
    body = response.json()
    assert body["total"] == 641
    assert len(body["items"]) == 5
    assert body["limit"] == 5
    assert body["offset"] == 5


def test_recompute_one_route_only(seeded, client_as, session):
    body = client_as("responsable").post("/risk/recompute", params={"route": "RN19"}).json()
    assert body["route"] == "RN19"
    assert body["segments"] == 104
    assert body["classes"] is not None
