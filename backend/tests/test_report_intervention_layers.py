"""CA-09: the report and intervention layers aggregate counts per segment."""

from tests.intervention_helpers import (
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)
from tests.report_helpers import post_report, segment_midpoint


def _features(client, layer: str) -> dict[int, dict]:
    response = client.get("/segments", params={"layer": layer})
    assert response.status_code == 200, response.text
    return {
        feature["properties"]["id"]: feature["properties"]
        for feature in response.json()["features"]
    }


def test_report_layer_counts_reports(seeded, session, client_as):
    reader = client_as("responsable")
    before = _features(reader, "signalements")
    assert all(props["classe"] == "non_calcule" for props in before.values())

    longitude, latitude = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), latitude, longitude)
    assert report.status_code == 201, report.text
    report_id = report.json()["segment_id"]

    after = _features(reader, "signalements")
    props = after[report_id]
    assert props["value"] == 1
    assert props["classe"] == 1
    assert props["color"].startswith("#")
    assert (
        sum(1 for value in after.values() if value["classe"] != "non_calcule") == 1
    )


def test_intervention_layer_counts_interventions(seeded, session, client_as):
    client = client_as("responsable")
    before = _features(client, "interventions")
    assert all(props["classe"] == "non_calcule" for props in before.values())

    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    created = create_intervention(client, recommendation.id)
    assert created.status_code == 201, created.text
    segment_id = created.json()["segment_id"]

    after = _features(client, "interventions")
    props = after[segment_id]
    assert props["value"] == 1
    assert props["classe"] == 1
    assert props["color"].startswith("#")
    assert (
        sum(1 for value in after.values() if value["classe"] != "non_calcule") == 1
    )
