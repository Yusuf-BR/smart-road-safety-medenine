"""GET /routes: six axes with counts consistent with the database (Prompt 05)."""

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Route, Segment

EXPECTED_AXES = {"RN1", "RN19", "RL941", "RR108", "RR117", "RR118"}


def _counts(session) -> dict[str, tuple[int, float]]:
    rows = session.execute(
        select(
            Route.code,
            func.count(Segment.id),
            func.coalesce(func.sum(Segment.longueur), 0.0),
        )
        .join(Segment, Segment.route_id == Route.id)
        .group_by(Route.code)
    ).all()
    return {code: (int(count), float(total)) for code, count, total in rows}


def test_routes_requires_a_token(seeded):
    assert TestClient(app).get("/routes").status_code == 401


def test_citoyen_can_list_routes(seeded, client_as):
    response = client_as("citoyen").get("/routes")
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert {item["code"] for item in items} == EXPECTED_AXES


def test_counts_are_consistent_with_the_database(seeded, client_as, session):
    expected = _counts(session)
    body = client_as("citoyen").get("/routes").json()
    by_code = {item["code"]: item for item in body["items"]}
    for code, (count, total) in expected.items():
        assert by_code[code]["nb_segments"] == count, code
        assert by_code[code]["longueur_totale_m"] == round(total, 1), code


def test_itinerary_counts_follow_table_1(seeded, client_as):
    body = client_as("citoyen").get("/routes").json()
    counts = {item["code"]: item["nb_itineraires"] for item in body["items"]}
    assert counts == {
        "RN1": 2,
        "RN19": 1,
        "RL941": 1,
        "RR108": 1,
        "RR117": 2,
        "RR118": 1,
    }
    assert sum(counts.values()) == 8


def test_every_route_has_a_source(seeded, client_as):
    body = client_as("citoyen").get("/routes").json()
    for item in body["items"]:
        source = item["source"]
        assert source is not None
        assert source["nom"]
        assert source["version"]
        assert isinstance(source["demo"], bool)
