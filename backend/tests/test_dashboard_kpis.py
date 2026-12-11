"""Dashboard KPIs equal direct database counts and filters behave (TB-01, TB-08)."""

from time import perf_counter

from fastapi.testclient import TestClient
from sqlalchemy import distinct, func, select

from app.main import app
from app.models import Intervention, Recommandation, Risque, Route, Segment, Signalement
from app.services.interventions import STATUTS
from app.services.risk_score import MENTION
from tests.intervention_helpers import (
    advance,
    create_intervention,
    prepare_validated_recommendations,
    seeded_responsable,
)
from tests.report_helpers import post_report, segment_midpoint

VALIDATED_REPORT_STATUSES = ("valide", "en_cours", "resolu")


def _setup(session, client_as, make_user):
    acteur = seeded_responsable(session)
    client = client_as("responsable")
    reco_rn1 = prepare_validated_recommendations(
        session, acteur, count=1, route_code="RN1"
    )[0]
    reco_rn19 = prepare_validated_recommendations(
        session, acteur, count=1, route_code="RN19"
    )[0]
    responsable_1 = make_user("responsable")
    first = create_intervention(
        client, reco_rn1.id, responsable_id=responsable_1.id
    ).json()
    second = create_intervention(client, reco_rn19.id).json()
    for response in advance(client, second["id"], "planifiee", "en_cours", "terminee"):
        assert response.status_code == 200, response.text

    citoyen = client_as("citoyen")
    lon, lat = segment_midpoint(session, "RN19-5000")
    r1 = post_report(citoyen, lat, lon).json()
    r2 = post_report(citoyen, lat, lon, categorie="eclairage").json()
    assert (
        client.patch(f"/reports/{r1['id']}/status", json={"statut": "valide"}).status_code
        == 200
    )
    assert r2["id"] != r1["id"]
    return first, second, responsable_1


def _segments(session, route: str | None = None) -> int:
    statement = (
        select(func.count(distinct(Risque.segment_id)))
        .select_from(Risque)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
    )
    if route is not None:
        statement = statement.where(Route.code == route)
    return session.scalar(statement) or 0


def _high_risk(session, route: str | None = None) -> int:
    statement = (
        select(func.count(distinct(Risque.segment_id)))
        .select_from(Risque)
        .join(Segment, Segment.id == Risque.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .where(Risque.classe.in_(("rouge", "noir")))
    )
    if route is not None:
        statement = statement.where(Route.code == route)
    return session.scalar(statement) or 0


def _reports(
    session,
    route: str | None = None,
    statut: str | None = None,
    validated: bool = False,
) -> int:
    statement = select(func.count()).select_from(Signalement)
    if route is not None:
        statement = statement.join(
            Segment, Segment.id == Signalement.segment_id
        ).join(Route, Route.id == Segment.route_id).where(Route.code == route)
    if statut is not None:
        statement = statement.where(Signalement.statut == statut)
    if validated:
        statement = statement.where(
            Signalement.statut.in_(VALIDATED_REPORT_STATUSES)
        )
    return session.scalar(statement) or 0


def _interventions(
    session,
    route: str | None = None,
    statut: str | None = None,
    responsable_id: int | None = None,
) -> dict[str, int]:
    statement = (
        select(Intervention.statut, func.count())
        .select_from(Intervention)
        .join(Recommandation, Recommandation.id == Intervention.recommandation_id)
        .join(Segment, Segment.id == Recommandation.segment_id)
        .join(Route, Route.id == Segment.route_id)
    )
    if route is not None:
        statement = statement.where(Route.code == route)
    if statut is not None:
        statement = statement.where(Intervention.statut == statut)
    if responsable_id is not None:
        statement = statement.where(Intervention.responsable_id == responsable_id)
    return dict(session.execute(statement.group_by(Intervention.statut)).all())


def test_indicators_equal_direct_counts(seeded, session, client_as, make_user):
    _first, _second, responsable_1 = _setup(session, client_as, make_user)
    session.expire_all()
    body = client_as("responsable").get("/dashboard/kpis").json()
    indicators = body["indicateurs"]

    assert indicators["segments_analyses"] == _segments(session)
    assert indicators["segments_risque_eleve"] == _high_risk(session)
    assert indicators["signalements_recus"] == _reports(session)
    assert indicators["signalements_valides_ou_resolus"] == _reports(
        session, validated=True
    )
    counts = _interventions(session)
    assert indicators["interventions_par_statut"] == {
        status: counts.get(status, 0) for status in STATUTS
    }
    assert indicators["interventions_total"] == sum(
        indicators["interventions_par_statut"].values()
    )
    assert responsable_1.id is not None
    assert body["mention"] == MENTION
    assert body["sources"]


def test_filters_change_results_coherently(seeded, session, client_as, make_user):
    _first, _second, responsable_1 = _setup(session, client_as, make_user)
    session.expire_all()
    client = client_as("responsable")

    rn1 = client.get("/dashboard/kpis", params={"route": "RN1"}).json()["indicateurs"]
    assert rn1["segments_analyses"] == _segments(session, route="RN1")
    assert rn1["segments_risque_eleve"] == _high_risk(session, route="RN1")
    assert rn1["signalements_recus"] == _reports(session, route="RN1")
    rn1_counts = _interventions(session, route="RN1")
    assert rn1["interventions_par_statut"] == {
        status: rn1_counts.get(status, 0) for status in STATUTS
    }

    finished = client.get(
        "/dashboard/kpis", params={"statut": "terminee"}
    ).json()["indicateurs"]
    # A report status filter does not apply to interventions and vice versa.
    assert finished["signalements_recus"] == _reports(session)
    assert finished["signalements_valides_ou_resolus"] == _reports(
        session, validated=True
    )
    finished_counts = _interventions(session, statut="terminee")
    assert finished["interventions_par_statut"] == {
        status: finished_counts.get(status, 0) for status in STATUTS
    }
    assert finished["interventions_par_statut"]["a_planifier"] == 0

    validated = client.get(
        "/dashboard/kpis", params={"statut": "valide"}
    ).json()["indicateurs"]
    assert validated["signalements_recus"] == _reports(session, statut="valide")
    assert validated["signalements_valides_ou_resolus"] == _reports(
        session, statut="valide", validated=True
    )
    all_counts = _interventions(session)
    assert validated["interventions_par_statut"] == {
        status: all_counts.get(status, 0) for status in STATUTS
    }

    by_responsable = client.get(
        "/dashboard/kpis", params={"responsable_id": responsable_1.id}
    ).json()["indicateurs"]
    responsible_counts = _interventions(session, responsable_id=responsable_1.id)
    assert by_responsable["interventions_par_statut"] == {
        status: responsible_counts.get(status, 0) for status in STATUTS
    }
    assert by_responsable["signalements_recus"] == _reports(session)

    future = client.get(
        "/dashboard/kpis", params={"date_from": "2100-01-01"}
    ).json()["indicateurs"]
    assert future["signalements_recus"] == 0
    assert future["signalements_valides_ou_resolus"] == 0
    assert future["interventions_total"] == 0
    # Segments are reference data: the period filter does not remove them.
    assert future["segments_analyses"] == _segments(session)


def test_roles_and_performance(seeded, session, client_as, make_user):
    _setup(session, client_as, make_user)

    assert TestClient(app).get("/dashboard/kpis").status_code == 401
    assert client_as("citoyen").get("/dashboard/kpis").status_code == 403
    assert client_as("admin").get("/dashboard/kpis").status_code == 200
    assert client_as("responsable").get("/dashboard/kpis").status_code == 200

    start = perf_counter()
    response = client_as("responsable").get("/dashboard/kpis")
    elapsed = perf_counter() - start
    assert response.status_code == 200
    assert elapsed < 2.0, f"{elapsed:.3f}s"
