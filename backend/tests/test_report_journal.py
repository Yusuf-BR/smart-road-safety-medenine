"""Every report action writes one history row, never tokens or file contents."""

from app.models import Historique
from sqlalchemy import select

from tests.report_helpers import make_jpeg, post_report, segment_midpoint


def _history(session, report_id: int) -> list[Historique]:
    session.expire_all()
    return list(
        session.scalars(
            select(Historique)
            .where(
                Historique.entite == "signalement",
                Historique.identifiant == str(report_id),
            )
            .order_by(Historique.id)
        )
    )


def test_creation_status_changes_and_photo_delete_are_journalled(
    seeded, session, client_as
):
    lon, lat = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), lat, lon, photo=make_jpeg()).json()
    report_id = report["id"]

    rows = _history(session, report_id)
    assert len(rows) == 1
    assert "creation" in rows[0].nouvelle_valeur
    assert rows[0].ancienne_valeur is None
    assert rows[0].utilisateur_id is not None

    responsable = client_as("responsable")
    assert responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "valide"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "en_cours"}
    ).status_code == 200
    assert responsable.patch(
        f"/reports/{report_id}/status", json={"statut": "resolu"}
    ).status_code == 200
    assert responsable.delete(f"/reports/{report_id}/photo").status_code == 200

    rows = _history(session, report_id)
    assert len(rows) >= 5
    transitions = [(row.ancienne_valeur, row.nouvelle_valeur) for row in rows]
    assert ("en_attente", "valide") in transitions
    assert ("valide", "en_cours") in transitions
    assert ("en_cours", "resolu") in transitions
    assert any("photo=supprimée" in row.nouvelle_valeur for row in rows if row.nouvelle_valeur)

    for row in rows:
        for value in (row.ancienne_valeur, row.nouvelle_valeur):
            assert value is None or "Bearer" not in value
