"""CR-02: creating and closing an intervention never changes the imported stars."""

import hashlib

from sqlalchemy import select

from app.models import Etoiles
from tests.intervention_helpers import (
    advance,
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)


def _snapshot(session):
    rows = session.execute(
        select(
            Etoiles.id,
            Etoiles.segment_id,
            Etoiles.usager,
            Etoiles.nombre_etoiles,
            Etoiles.periode,
        ).order_by(Etoiles.id)
    ).all()
    digest = hashlib.sha256(repr([tuple(row) for row in rows]).encode("utf-8")).hexdigest()
    return len(rows), digest


def test_closing_an_intervention_keeps_stars_identical(seeded, session, client_as):
    before = _snapshot(session)
    client = client_as("responsable")
    recommendation = prepare_validated_recommendations(
        session, seeded_responsable(session)
    )[0]
    created = create_intervention(client, recommendation.id)
    assert created.status_code == 201, created.text

    for response in advance(
        client, created.json()["id"], "planifiee", "en_cours", "terminee"
    ):
        assert response.status_code == 200, response.text

    session.expire_all()
    assert _snapshot(session) == before
