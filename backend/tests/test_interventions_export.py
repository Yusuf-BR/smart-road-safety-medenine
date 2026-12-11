"""Optional TB-10: CSV export of the tracking table, injection-safe."""

import csv
import io

from app.main import app
from app.models import Recommandation
from app.services.interventions import neutralise_cell
from fastapi.testclient import TestClient

from tests.intervention_helpers import (
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def test_cells_starting_with_formula_characters_are_neutralised():
    assert neutralise_cell("=cmd") == "'=cmd"
    assert neutralise_cell("+cmd") == "'+cmd"
    assert neutralise_cell("-cmd") == "'-cmd"
    assert neutralise_cell("@cmd") == "'@cmd"
    assert neutralise_cell("normal") == "normal"
    assert neutralise_cell(None) == ""


def test_export_matches_the_tracking_table(seeded, session, client_as):
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    intervention = create_intervention(client, recommendation.id).json()
    assert (
        client.patch(
            f"/interventions/{intervention['id']}", json={"statut": "planifiee"}
        ).status_code
        == 200
    )

    response = client.get("/interventions/export.csv")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0][0] == "Segment"
    assert len(rows) >= 2
    data = next(row for row in rows[1:] if row[0] == intervention["segment_code"])
    assert data[1] == intervention["route"]
    assert data[9] == "Planifiée"


def test_export_neutralises_a_dangerous_justification(seeded, session, client_as):
    acteur = seeded_responsable(session)
    recommendation = prepare_validated_recommendations(session, acteur)[0]
    dangerous = Recommandation(
        segment_id=recommendation.segment_id,
        contre_mesure_id=None,
        regle="RG-12",
        justification="=SUM(A1:A2)",
        statut="validee",
        valide_par=acteur.id,
    )
    session.add(dangerous)
    session.flush()

    client = client_as("responsable")
    created = create_intervention(client, dangerous.id)
    assert created.status_code == 201, created.text

    response = client.get("/interventions/export.csv")
    assert response.status_code == 200
    assert "'=SUM(A1:A2)" in response.text


def test_export_roles(seeded, client_as):
    assert TestClient(app).get("/interventions/export.csv").status_code == 401
    assert client_as("citoyen").get("/interventions/export.csv").status_code == 403
    assert client_as("admin").get("/interventions/export.csv").status_code == 403
    assert client_as("responsable").get("/interventions/export.csv").status_code == 200
