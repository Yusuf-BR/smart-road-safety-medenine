"""Dashboard charts: five classes, seven categories, four statuses (TB-07, CR-04)."""

from app.services.classification import CLASSES
from app.services.interventions import STATUT_LABELS, STATUTS
from app.services.report_categories import CATEGORY_KEYS
from app.services.risk_score import MENTION


def test_charts_are_complete_and_use_the_official_labels(seeded, client_as):
    client = client_as("responsable")
    assert client.post("/risk/recompute").status_code == 200
    body = client.get("/dashboard/kpis").json()
    charts = body["graphiques"]

    classes = charts["segments_par_classe"]
    assert len(classes) == 5
    assert [item["classe_index"] for item in classes] == [1, 2, 3, 4, 5]
    assert [item["color"] for item in classes] == [meta["color"] for meta in CLASSES]
    assert [item["label"] for item in classes] == [meta["label"] for meta in CLASSES]
    assert sum(item["count"] for item in classes) == body["indicateurs"][
        "segments_analyses"
    ]

    categories = charts["signalements_par_categorie"]
    assert len(categories) == 7
    assert [item["categorie"] for item in categories] == list(CATEGORY_KEYS)
    assert all(item["label"] for item in categories)
    assert sum(item["count"] for item in categories) == body["indicateurs"][
        "signalements_recus"
    ]
    # Zero counts are included.
    assert all(item["count"] == 0 for item in categories)

    statuses = charts["interventions_par_statut"]
    assert len(statuses) == 4
    assert [item["statut"] for item in statuses] == list(STATUTS)
    assert [item["statut_label"] for item in statuses] == [
        STATUT_LABELS[status] for status in STATUTS
    ]
    assert sum(item["count"] for item in statuses) == body["indicateurs"][
        "interventions_total"
    ]
    assert all(item["count"] == 0 for item in statuses)

    assert body["mention"] == MENTION
    assert body["sources"]
    assert all("demo" in source for source in body["sources"])
