"""Citizen-report endpoints (Module 3, Prompt 06).

Routers only validate input, call a service and map exceptions. Every report
route requires authentication; only a `responsable` may change a status. A
report never writes an iRAP attribute or a star (CR-14).
"""

from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.report import (
    AlertPage,
    PhotoDeleteOut,
    ReportCategoryPage,
    ReportNoticeOut,
    ReportOut,
    ReportPage,
    ReportStatusIn,
)
from app.services import photos
from app.services import reports as service
from app.services.report_categories import CATEGORIES, NOTICE

router = APIRouter(tags=["signalements"])

authenticated = require_role("admin", "responsable", "citoyen")
responsable_only = require_role("responsable")
staff = require_role("admin", "responsable")

STATUTS_SIGNALEMENT_PATTERN = "^(en_attente|valide|rejete|en_cours|resolu)$"
STATUTS_ALERTE_PATTERN = "^(active|traitee)$"
CATEGORIES_PATTERN = (
    "^(nids_de_poule|signalisation|obstacles|danger_pieton|eclairage|intersection|autre_danger)$"
)


def _http_error(error: Exception) -> HTTPException:
    """Map a service error to the documented HTTP status."""
    if isinstance(error, service.RateLimited):
        return HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(error))
    if isinstance(error, (service.ReportNotFound, service.NoPhoto)):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(error))
    if isinstance(error, service.NotResponsable):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(error))
    if isinstance(error, service.InvalidTransition):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    if isinstance(error, photos.PhotoTooLarge):
        return HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(error))
    # MissingConsent, InvalidCategory, InvalidDescription, InvalidCoordinates,
    # BeyondAttachment, NoSegment, MissingMotif, InvalidStatus, InvalidPhoto.
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error))


@router.get(
    "/reports/categories",
    response_model=ReportCategoryPage,
    summary="Catégories de signalement et familles iRAP",
)
def list_categories(
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """The seven categories, their French label, iRAP family and example ids."""
    return {"items": list(CATEGORIES)}


@router.get(
    "/reports/notice",
    response_model=ReportNoticeOut,
    summary="Notice de confidentialité",
)
def privacy_notice(
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """Consent, photo warning, Tunisian law n° 2004-63 and minimal data."""
    return NOTICE


@router.post(
    "/reports",
    status_code=status.HTTP_201_CREATED,
    response_model=ReportOut,
    summary="Créer un signalement citoyen",
)
def create_report(
    categorie: str = Form(...),
    description: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    consentement: bool = Form(...),
    photo: UploadFile | None = File(None),
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(authenticated),
) -> dict:
    """Attach the point to the nearest segment, detect duplicates, store a photo."""
    photo_data = None
    if photo is not None and photo.filename:
        photo_data = photo.file.read(photos.MAX_PHOTO_BYTES + 1)
    try:
        item = service.create_report(
            session,
            current_user,
            categorie,
            description,
            latitude,
            longitude,
            consentement,
            photo_data,
        )
    except (service.ReportError, photos.PhotoTooLarge, photos.InvalidPhoto) as error:
        raise _http_error(error) from error
    session.commit()
    return item


@router.get(
    "/reports/mine",
    response_model=ReportPage,
    summary="Mes signalements",
)
def my_reports(
    statut: str | None = Query(None, pattern=STATUTS_SIGNALEMENT_PATTERN),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(authenticated),
) -> dict:
    """The reports of the current user, paginated, optionally filtered by status."""
    items, total = service.list_reports(
        session, utilisateur=current_user, statut=statut, limit=limit, offset=offset
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/reports",
    response_model=ReportPage,
    summary="Lister tous les signalements",
)
def list_reports(
    statut: str | None = Query(None, pattern=STATUTS_SIGNALEMENT_PATTERN),
    route: str | None = None,
    categorie: str | None = Query(None, pattern=CATEGORIES_PATTERN),
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(responsable_only),
) -> dict:
    """All reports with filters, responsable only."""
    items, total = service.list_reports(
        session,
        statut=statut,
        route_code=route,
        categorie=categorie,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/reports/{report_id}",
    response_model=ReportOut,
    summary="Détail d'un signalement",
)
def get_report(
    report_id: int,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(authenticated),
) -> dict:
    """Owner, responsable or admin only; anyone else gets 404 (no enumeration)."""
    item = service.get_report_for_user(session, report_id, current_user)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Signalement introuvable")
    return item


@router.get("/reports/{report_id}/photo", summary="Photo d'un signalement")
def get_report_photo(
    report_id: int,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(authenticated),
) -> Response:
    """Stream the stored photo. Owner, responsable and admin only; 404 otherwise."""
    result = service.get_report_photo(session, report_id, current_user)
    if result is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo introuvable")
    report, data = result
    assert report.photo_path is not None
    return Response(
        content=data,
        media_type=photos.media_type(report.photo_path),
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.patch(
    "/reports/{report_id}/status",
    response_model=ReportOut,
    summary="Valider ou rejeter un signalement",
)
def patch_status(
    report_id: int,
    payload: ReportStatusIn,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Human validation only (CR-11). A rejection needs a motif."""
    try:
        item = service.update_status(
            session, report_id, payload.statut, current_user, motif=payload.motif
        )
    except (service.ReportError, service.NotResponsable) as error:
        raise _http_error(error) from error
    session.commit()
    return item


@router.delete(
    "/reports/{report_id}/photo",
    response_model=PhotoDeleteOut,
    summary="Supprimer la photo d'un signalement",
)
def delete_photo(
    report_id: int,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Delete the file and clear the path, keeping the report (personal data)."""
    try:
        result = service.delete_report_photo(session, report_id, current_user)
    except (service.ReportError, service.NotResponsable) as error:
        raise _http_error(error) from error
    session.commit()
    return result


@router.get(
    "/alerts",
    response_model=AlertPage,
    summary="Lister les alertes de segments",
)
def list_alerts(
    route: str | None = None,
    statut: str | None = Query(None, pattern=STATUTS_ALERTE_PATTERN),
    segment_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    """Alerts raised by validated reports, admin and responsable."""
    items, total = service.list_alerts(
        session,
        route_code=route,
        statut=statut,
        segment_id=segment_id,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}
