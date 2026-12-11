"""CR-03: the score is a decision indicator, never stars nor a prediction."""

from app.services.risk_score import MENTION

FORBIDDEN = ("etoile", "étoile", "star")


def _walk(value):
    """Yield every key and every string value of a JSON payload."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)
    elif isinstance(value, str):
        yield value


def _assert_clean(payload):
    for text in _walk(payload):
        lowered = text.lower()
        for word in FORBIDDEN:
            assert word not in lowered, text


def test_risk_list_has_no_star_wording(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    body = client.get("/risk/segments", params={"limit": 100}).json()
    _assert_clean(body)


def test_risk_detail_has_no_star_wording_and_carries_the_mention(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    item = client.get("/risk/segments", params={"limit": 1}).json()["items"][0]
    body = client.get(f"/risk/segments/{item['segment_id']}").json()
    _assert_clean(body)
    assert body["mention"] == MENTION


def test_recommendations_have_no_star_wording(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    client.post("/recommendations/generate")
    body = client.get("/recommendations", params={"limit": 100}).json()
    _assert_clean(body)
