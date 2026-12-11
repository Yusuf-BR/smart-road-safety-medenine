"""GET /meta/methodology: CR-10 banner, CR-12 note, CR-03 mention (Prompt 05)."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.risk_score import MENTION


def test_requires_a_token(seeded):
    assert TestClient(app).get("/meta/methodology").status_code == 401


def test_three_methodology_texts_are_present(seeded, client_as):
    response = client_as("citoyen").get("/meta/methodology")
    assert response.status_code == 200, response.text
    body = response.json()

    # CR-10: the infrastructure-pillar banner.
    assert "volet infrastructure du Système Sûr" in body["bandeau_infrastructure"]

    # CR-12: under-reporting and the complementary proactive approach.
    note = body["note_sous_declaration"].lower()
    assert "sous-déclar" in note
    assert "proactive" in note
    assert "infrastructure" in note

    # CR-03: the decision-support mention, never a prediction.
    assert body["mention"] == MENTION
