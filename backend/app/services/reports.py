"""Citizen report logic (Module 3, Prompt 06).

A report never updates an iRAP attribute, a star or a segment speed (CR-14). A
validated report creates exactly one alert on its segment and feeds the
"validated reports" factor of the score.

Pure decisions live here; the router only validates and maps exceptions.
"""

from datetime import date, datetime, time, timedelta, timezone

from geoalchemy2 import Geography
from sqlalchemy import cast, func, select
from sqlalchemy.orm import Session

from app.models import AlerteSegment, Historique, Route, Segment, Signalement, Utilisateur
from app.services import photos
from app.services.report_categories import CATEGORY_KEYS, get_family
from app.services.risk import load_parameters, recompute_segment

# Rough bounding box of the Médenine governorate (WGS84, lon/lat).
MEDENINE_BBOX = (9.8, 32.4, 11.7, 34.2)

DESCRIPTION_MIN = 5
DESCRIPTION_MAX = 1000
DUPLICATE_RADIUS_M = 25.0
DUPLICATE_WINDOW_DAYS = 7

# Legal status graph (SC-05). Rejected and resolved are terminal.
ALLOWED_TRANSITIONS = {
    "en_attente": {"valide", "rejete"},
    "valide": {"en_cours"},
    "en_cours": {"resolu"},
    "rejete": set(),
    "resolu": set(),
}


class ReportError(Exception):
    """Base class of the report errors mapped to HTTP codes by the router."""


class InvalidCategory(ReportError):
    pass


class InvalidDescription(ReportError):
    pass


class MissingConsent(ReportError):
    pass


class InvalidCoordinates(ReportError):
    pass


class NoSegment(ReportError):
    pass


class RateLimited(ReportError):
    pass


class ReportNotFound(ReportError):
    pass


class NoPhoto(ReportError):
    pass


class InvalidStatus(ReportError):
    pass


class InvalidTransition(ReportError):
    pass


class MissingMotif(ReportError):
    pass


class NotResponsable(PermissionError):
    """Only a `responsable` may validate or reject a report (CR-11)."""


class BeyondAttachment(ReportError):
    """The nearest segment is farther than the versioned maximum distance."""

    def __init__(self, distance_m: float, maximum_m: float):
        self.distance_m = distance_m
        self.maximum_m = maximum_m
        super().__init__(
            "Le point est trop éloigné de la route "
            f"(distance {distance_m:.0f} m, maximum {maximum_m:.0f} m)."
        )


def utcnow() -> datetime:
    """Current UTC time. Tests monkeypatch this to control the clock."""
    return datetime.now(timezone.utc)


def _inside_bbox(lon: float, lat: float) -> bool:
    minx, miny, maxx, maxy = MEDENINE_BBOX
    return minx <= lon <= maxx and miny <= lat <= maxy


def _point_wkt(lon: float, lat: float) -> str:
    return f"SRID=4326;POINT({lon:.6f} {lat:.6f})"


def _point_expression(lon: float, lat: float):
    return func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)


def _journal(
    session: Session,
    entite: str,
    identifiant: str,
    old: str | None,
    new: str,
    utilisateur_id: int | None,
) -> None:
    session.add(
        Historique(
            entite=entite,
            identifiant=identifiant,
            ancienne_valeur=old,
            nouvelle_valeur=new,
            utilisateur_id=utilisateur_id,
        )
    )


def nearest_segment(
    session: Session, lon: float, lat: float, max_distance_m: float
) -> tuple[Segment, str, float]:
    """Nearest segment by `<->` candidate then exact geography distance (SC-04)."""
    if not _inside_bbox(lon, lat):
        raise InvalidCoordinates("Les coordonnées sont hors du gouvernorat de Médenine.")

    point = _point_expression(lon, lat)
    distance = func.ST_Distance(
        cast(Segment.geometrie, Geography), cast(point, Geography)
    ).label("distance_m")
    row = session.execute(
        select(Segment, Route.code, distance)
        .join(Route, Route.id == Segment.route_id)
        .order_by(Segment.geometrie.op("<->")(point))
        .limit(1)
    ).first()
    if row is None:
        raise NoSegment("Aucun segment routier n'est disponible.")
    segment, route_code, distance_m = row
    distance_value = float(distance_m) if distance_m is not None else 0.0
    if distance_value > max_distance_m:
        raise BeyondAttachment(distance_value, max_distance_m)
    return segment, route_code, distance_value


def _duplicate_id(
    session: Session, categorie: str, lon: float, lat: float, since: datetime
) -> int | None:
    """Id of a recent, same-category, non-rejected report within 25 m (SC-09)."""
    point = _point_expression(lon, lat)
    return session.scalars(
        select(Signalement.id)
        .where(
            Signalement.categorie == categorie,
            Signalement.statut != "rejete",
            Signalement.created_at >= since,
            func.ST_DWithin(
                cast(Signalement.point, Geography),
                cast(point, Geography),
                DUPLICATE_RADIUS_M,
            ),
        )
        .order_by(Signalement.id)
        .limit(1)
    ).first()


def _start_of_day(now: datetime) -> datetime:
    return datetime.combine(now.date(), time.min, tzinfo=timezone.utc)


def _count_today(session: Session, utilisateur_id: int, now: datetime) -> int:
    return session.scalar(
        select(func.count())
        .select_from(Signalement)
        .where(
            Signalement.utilisateur_id == utilisateur_id,
            Signalement.created_at >= _start_of_day(now),
        )
    ) or 0


def _item(
    report: Signalement,
    segment_code: str | None,
    route_code: str | None,
    lon: float,
    lat: float,
) -> dict:
    return {
        "id": report.id,
        "utilisateur_id": report.utilisateur_id,
        "categorie": report.categorie,
        "description": report.description,
        "statut": report.statut,
        "motif_rejet": report.motif_rejet,
        "point": {"lon": float(lon), "lat": float(lat)},
        "segment_id": report.segment_id,
        "segment_code": segment_code,
        "route": route_code,
        "distance_rattachement_m": report.distance_rattachement_m,
        "doublon_de_id": report.doublon_de_id,
        "has_photo": report.photo_path is not None,
        "valide_par": report.valide_par,
        "valide_le": report.valide_le,
        "created_at": report.created_at,
        "updated_at": report.updated_at,
    }


def create_report(
    session: Session,
    utilisateur: Utilisateur,
    categorie: str,
    description: str,
    latitude: float,
    longitude: float,
    consentement: bool,
    photo_data: bytes | None = None,
    now: datetime | None = None,
) -> dict:
    """Validate and store a new citizen report, then journal it (SC-01..SC-10)."""
    now = now or utcnow()
    if not consentement:
        raise MissingConsent("Le consentement est obligatoire pour créer un signalement.")
    if categorie not in CATEGORY_KEYS:
        raise InvalidCategory(f"Catégorie inconnue : {categorie}.")
    text = (description or "").strip()
    if not (DESCRIPTION_MIN <= len(text) <= DESCRIPTION_MAX):
        raise InvalidDescription(
            f"La description doit contenir entre {DESCRIPTION_MIN} et "
            f"{DESCRIPTION_MAX} caractères."
        )
    if not _inside_bbox(longitude, latitude):
        raise InvalidCoordinates("Les coordonnées sont hors du gouvernorat de Médenine.")

    params = load_parameters(session)
    max_distance = float(params["distance_max_rattachement_m"])

    if utilisateur.role == "citoyen":
        daily_max = int(float(params["signalements_max_par_jour"]))
        if _count_today(session, utilisateur.id, now) >= daily_max:
            raise RateLimited(
                "Limite de signalements par jour atteinte. Réessayez demain."
            )

    segment, route_code, distance = nearest_segment(
        session, longitude, latitude, max_distance
    )
    duplicate_id = _duplicate_id(
        session,
        categorie,
        longitude,
        latitude,
        now - timedelta(days=DUPLICATE_WINDOW_DAYS),
    )

    photo_path = None
    if photo_data is not None:
        photo_path = photos.process_photo(photo_data)

    report = Signalement(
        utilisateur_id=utilisateur.id,
        categorie=categorie,
        description=text,
        photo_path=photo_path,
        point=_point_wkt(longitude, latitude),
        segment_id=segment.id,
        statut="en_attente",
        distance_rattachement_m=round(distance, 1),
        doublon_de_id=duplicate_id,
        created_at=now,
        updated_at=now,
    )
    session.add(report)
    session.flush()
    _journal(
        session,
        "signalement",
        str(report.id),
        None,
        f"creation;categorie={categorie};statut=en_attente",
        utilisateur.id,
    )
    session.flush()
    return _item(report, segment.code, route_code, longitude, latitude)


def _report_row(session: Session):
    """A report query with its joined segment, route and point coordinates."""
    return (
        select(
            Signalement,
            Segment.code.label("segment_code"),
            Route.code.label("route_code"),
            func.ST_X(Signalement.point).label("lon"),
            func.ST_Y(Signalement.point).label("lat"),
        )
        .outerjoin(Segment, Segment.id == Signalement.segment_id)
        .outerjoin(Route, Route.id == Segment.route_id)
    )


def list_reports(
    session: Session,
    utilisateur: Utilisateur | None = None,
    statut: str | None = None,
    route_code: str | None = None,
    categorie: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Paginated reports. `utilisateur` restricts to that owner (SC-07)."""
    statement = _report_row(session)
    if utilisateur is not None:
        statement = statement.where(Signalement.utilisateur_id == utilisateur.id)
    if statut is not None:
        statement = statement.where(Signalement.statut == statut)
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if categorie is not None:
        statement = statement.where(Signalement.categorie == categorie)
    if date_from is not None:
        statement = statement.where(
            Signalement.created_at
            >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        )
    if date_to is not None:
        statement = statement.where(
            Signalement.created_at
            <= datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        )
    statement = statement.order_by(
        Signalement.created_at.desc(), Signalement.id.desc()
    )

    items = [
        _item(report, segment_code, route, lon, lat)
        for report, segment_code, route, lon, lat in session.execute(statement)
    ]
    return items[offset : offset + limit], len(items)


def get_report_for_user(
    session: Session, report_id: int, utilisateur: Utilisateur
) -> dict | None:
    """A report if the user is its owner, an admin or a responsable; else None.

    A non-owner receives 404 (no enumeration) from the router.
    """
    row = session.execute(
        _report_row(session).where(Signalement.id == report_id)
    ).first()
    if row is None:
        return None
    report, segment_code, route, lon, lat = row
    if utilisateur.role in ("admin", "responsable") or report.utilisateur_id == utilisateur.id:
        return _item(report, segment_code, route, lon, lat)
    return None


def get_report_photo(
    session: Session, report_id: int, utilisateur: Utilisateur
) -> tuple[Signalement, bytes] | None:
    """The stored photo if the user may see the report, else None."""
    report = session.get(Signalement, report_id)
    if report is None:
        return None
    if utilisateur.role not in ("admin", "responsable") and report.utilisateur_id != utilisateur.id:
        return None
    if not report.photo_path:
        return None
    try:
        return report, photos.read_photo(report.photo_path)
    except photos.PhotoNotFound:
        return None


def _ensure_alert(
    session: Session,
    report: Signalement,
    acteur: Utilisateur,
    now: datetime,
) -> AlerteSegment:
    """Create the single alert of a validated report, idempotently (SC-11)."""
    existing = session.scalars(
        select(AlerteSegment).where(AlerteSegment.signalement_id == report.id)
    ).first()
    if existing is not None:
        return existing
    alert = AlerteSegment(
        segment_id=report.segment_id,
        signalement_id=report.id,
        categorie=report.categorie,
        famille_irap=get_family(report.categorie),
        statut="active",
        created_at=now,
    )
    session.add(alert)
    session.flush()
    _journal(
        session,
        "alerte",
        str(alert.id),
        None,
        f"creation;segment={report.segment_id};famille={alert.famille_irap}",
        acteur.id,
    )
    return alert


def _close_alert(session: Session, report: Signalement, acteur: Utilisateur) -> None:
    """Set the alert to `traitee` when the report is resolved."""
    alert = session.scalars(
        select(AlerteSegment).where(AlerteSegment.signalement_id == report.id)
    ).first()
    if alert is not None and alert.statut != "traitee":
        alert.statut = "traitee"
        _journal(
            session,
            "alerte",
            str(alert.id),
            "active",
            "traitee",
            acteur.id,
        )


def update_status(
    session: Session,
    report_id: int,
    statut: str,
    acteur: Utilisateur | None,
    motif: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Move a report through the legal status graph (SC-05, SC-06, CR-11).

    Only a `responsable` may call it (defence in depth, besides the router
    guard). A rejection needs a motif. Validation creates one alert and
    recomputes that single segment so the report factor is reflected.
    """
    if acteur is None or acteur.role != "responsable":
        raise NotResponsable("Seul un responsable peut valider ou rejeter (CR-11).")
    if statut not in ("valide", "rejete", "en_cours", "resolu"):
        raise InvalidStatus(f"Statut inconnu : {statut}.")
    report = session.get(Signalement, report_id)
    if report is None:
        raise ReportNotFound(f"Signalement {report_id} introuvable.")
    if statut not in ALLOWED_TRANSITIONS.get(report.statut, set()):
        raise InvalidTransition(
            f"Transition impossible de '{report.statut}' vers '{statut}'."
        )
    if statut == "rejete" and not (motif or "").strip():
        raise MissingMotif("Un motif est obligatoire pour rejeter un signalement.")

    now = now or utcnow()
    old = report.statut
    report.statut = statut
    report.updated_at = now
    if statut in ("valide", "rejete"):
        report.valide_par = acteur.id
        report.valide_le = now
        report.motif_rejet = motif.strip() if statut == "rejete" else None
    session.flush()

    detail = f"{statut};motif={motif.strip()}" if statut == "rejete" else statut
    _journal(session, "signalement", str(report.id), old, detail, acteur.id)

    if statut == "valide":
        _ensure_alert(session, report, acteur, now)
        recompute_segment(session, report.segment_id, acteur.id)
    elif statut == "resolu":
        _close_alert(session, report, acteur)

    session.flush()
    return get_report_for_user(session, report.id, acteur) or {}


def delete_report_photo(
    session: Session, report_id: int, acteur: Utilisateur
) -> dict:
    """Delete the stored photo, keep the report, write history (SC-08)."""
    report = session.get(Signalement, report_id)
    if report is None:
        raise ReportNotFound(f"Signalement {report_id} introuvable.")
    if not report.photo_path:
        raise NoPhoto("Aucune photo pour ce signalement.")
    old = report.photo_path
    photos.delete_photo(old)
    report.photo_path = None
    report.updated_at = utcnow()
    _journal(
        session,
        "signalement",
        str(report.id),
        f"photo={old}",
        "photo=supprimée",
        acteur.id,
    )
    session.flush()
    return {"id": report.id, "has_photo": False}


def list_alerts(
    session: Session,
    route_code: str | None = None,
    statut: str | None = None,
    segment_id: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[dict], int]:
    """Alerts with their segment and route, newest first."""
    statement = (
        select(AlerteSegment, Segment.code, Route.code)
        .join(Segment, Segment.id == AlerteSegment.segment_id)
        .join(Route, Route.id == Segment.route_id)
        .order_by(AlerteSegment.created_at.desc(), AlerteSegment.id.desc())
    )
    if route_code is not None:
        statement = statement.where(Route.code == route_code)
    if statut is not None:
        statement = statement.where(AlerteSegment.statut == statut)
    if segment_id is not None:
        statement = statement.where(AlerteSegment.segment_id == segment_id)

    items = [
        {
            "id": alert.id,
            "segment_id": alert.segment_id,
            "segment_code": segment_code,
            "route": route,
            "signalement_id": alert.signalement_id,
            "categorie": alert.categorie,
            "famille_irap": alert.famille_irap,
            "statut": alert.statut,
            "created_at": alert.created_at,
        }
        for alert, segment_code, route in session.execute(statement)
    ]
    return items[offset : offset + limit], len(items)
