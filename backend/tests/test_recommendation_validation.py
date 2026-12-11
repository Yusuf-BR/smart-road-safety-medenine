"""CR-11: no recommendation reaches 'validee' without a responsable."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.models import Historique, Recommandation
from app.services.recommandations import NotResponsable, update_status


def _prepare(client) -> list[dict]:
    assert client.post("/risk/recompute").status_code == 200
    generated = client.post("/recommendations/generate")
    assert generated.status_code == 200, generated.text
    assert generated.json()["created"] > 0
    response = client.get("/recommendations", params={"limit": 5, "sort": "priorite"})
    assert response.status_code == 200
    return response.json()["items"]


def test_no_role_gets_401_or_403(seeded, client_as):
    assert TestClient(app).post("/recommendations/generate").status_code == 401
    assert client_as("citoyen").post("/recommendations/generate").status_code == 403
    assert TestClient(app).get("/recommendations").status_code == 401
    assert client_as("citoyen").get("/recommendations").status_code == 403


def test_admin_cannot_validate(seeded, client_as):
    responsable = client_as("responsable")
    items = _prepare(responsable)
    response = client_as("admin").patch(
        f"/recommendations/{items[0]['id']}", json={"statut": "validee"}
    )
    assert response.status_code == 403


def test_citoyen_cannot_validate(seeded, client_as):
    responsable = client_as("responsable")
    items = _prepare(responsable)
    response = client_as("citoyen").patch(
        f"/recommendations/{items[0]['id']}", json={"statut": "validee"}
    )
    assert response.status_code == 403


def test_responsable_validates(seeded, client_as, session):
    client = client_as("responsable")
    items = _prepare(client)
    response = client.patch(
        f"/recommendations/{items[0]['id']}", json={"statut": "validee"}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["statut"] == "validee"
    assert body["valide_par"] is not None

    history = session.scalars(
        select(Historique).where(
            Historique.entite == "recommandation",
            Historique.identifiant == str(items[0]["id"]),
        )
    ).all()
    assert len(history) == 1
    assert history[0].ancienne_valeur == "proposee"
    assert history[0].nouvelle_valeur == "validee"


def test_rejection_needs_a_motif(seeded, client_as):
    client = client_as("responsable")
    items = _prepare(client)
    response = client.patch(
        f"/recommendations/{items[0]['id']}", json={"statut": "rejetee"}
    )
    assert response.status_code == 422


def test_rejection_with_a_motif_is_recorded(seeded, client_as, session):
    client = client_as("responsable")
    items = _prepare(client)
    response = client.patch(
        f"/recommendations/{items[0]['id']}",
        json={"statut": "rejetee", "motif": "hors priorité"},
    )
    assert response.status_code == 200
    history = session.scalars(
        select(Historique).where(
            Historique.identifiant == str(items[0]["id"]),
            Historique.entite == "recommandation",
        )
    ).one()
    assert "hors priorité" in history.nouvelle_valeur


def test_second_transition_gives_409(seeded, client_as):
    client = client_as("responsable")
    items = _prepare(client)
    target = items[0]["id"]
    assert client.patch(f"/recommendations/{target}", json={"statut": "validee"}).status_code == 200
    assert (
        client.patch(f"/recommendations/{target}", json={"statut": "rejetee", "motif": "x"}).status_code
        == 409
    )


def test_generation_never_creates_validee(seeded, client_as, session):
    client = client_as("responsable")
    _prepare(client)
    validated = session.scalar(
        select(func.count())
        .select_from(Recommandation)
        .where(Recommandation.statut == "validee")
    )
    assert validated == 0


def test_regeneration_does_not_reset_a_validated_row(seeded, client_as, session):
    client = client_as("responsable")
    items = _prepare(client)
    target = items[0]["id"]
    client.patch(f"/recommendations/{target}", json={"statut": "validee"})
    client.post("/recommendations/generate")
    session.expire_all()
    recommendation = session.get(Recommandation, target)
    assert recommendation.statut == "validee"


def test_generation_is_idempotent(seeded, client_as):
    client = client_as("responsable")
    client.post("/risk/recompute")
    first = client.post("/recommendations/generate").json()
    second = client.post("/recommendations/generate").json()
    assert first["created"] > 0
    assert second["created"] == 0
    assert second["skipped"] == first["created"]


def test_service_refuses_a_non_responsable(seeded, client_as, session, make_user):
    client = client_as("responsable")
    items = _prepare(client)
    citoyen = make_user("citoyen")
    admin = make_user("admin")
    for actor in (citoyen, admin, None):
        with pytest.raises(NotResponsable):
            update_status(session, items[0]["id"], "validee", actor)


def test_list_shows_countermeasure_cost_and_bcr(seeded, client_as):
    client = client_as("responsable")
    _prepare(client)
    items = client.get("/recommendations", params={"limit": 50}).json()["items"]
    with_counter = next(item for item in items if item["contre_mesure"])
    assert with_counter["contre_mesure"]["id_irap"]
    assert with_counter["alternatives"]
    assert with_counter["cout_estime"] is not None
    assert with_counter["bcr_label"].startswith("BCR de référence du rapport")
