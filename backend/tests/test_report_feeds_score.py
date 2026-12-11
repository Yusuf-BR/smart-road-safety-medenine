"""A validated report feeds the score without a full recompute (SC-11, CR-14)."""

from app.models import Segment
from sqlalchemy import select

from tests.report_helpers import post_report, segment_midpoint


def _factor(body: dict, key: str) -> dict:
    return next(factor for factor in body["facteurs"] if factor["key"] == key)


def test_validating_a_report_increases_the_reports_factor(seeded, session, client_as):
    segment_id = session.scalar(select(Segment.id).where(Segment.code == "RN19-5000"))
    responsable = client_as("responsable")

    assert responsable.post("/risk/recompute").status_code == 200
    before = responsable.get(f"/risk/segments/{segment_id}").json()
    before_factor = _factor(before, "signalements")

    lon, lat = segment_midpoint(session, "RN19-5000")
    report = post_report(client_as("citoyen"), lat, lon).json()
    assert report["segment_id"] == segment_id

    validated = responsable.patch(
        f"/reports/{report['id']}/status", json={"statut": "valide"}
    )
    assert validated.status_code == 200, validated.text

    after = responsable.get(f"/risk/segments/{segment_id}").json()
    after_factor = _factor(after, "signalements")

    assert after_factor["valeur_normalisee"] > before_factor["valeur_normalisee"]
    assert after_factor["contribution"] > before_factor["contribution"]
    assert after["score"] > before["score"]
