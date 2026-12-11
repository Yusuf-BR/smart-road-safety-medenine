"""Intervention endpoints (Module 5, Prompt 07).

Routers only validate, call the service and map exceptions. Creating, editing and
closing require a `responsable` (CR-11); reading is open to admin and responsable.
"""

from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.intervention import (
    AvantApresOut,
    HistoryPage,
    InterventionCreateIn,
    InterventionOut,
    InterventionPage,
    InterventionPatchIn,
)
from app.services import interventions as service

router = APIRouter(prefix="/interventions", tags=["interventions"])

staff = require_role("admin", "responsable")
responsable_only = require_role("responsable")

STATUTS_PATTERN = "^(a_planifier|planifiee|en_cours|terminee)$"


def _http_error(error: Exception) -> HTTPException:
    """Map a service error to the documented HTTP status."""
    if isinstance(error, (service.InterventionNotFound, service.RecommendationNotFound)):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(error))
    if isinstance(error, service.NotResponsable):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(error))
    if isinstance(
        error,
        (
            service.RecommendationNotValidated,
            service.ActiveInterventionExists,
            service.InvalidTransition,
        ),
    ):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error))


@router.get("/export.csv", summary="Exporter le suivi des interventions en CSV")
def export_csv(
    route: str | None = None,
    statut: str | None = Query(None, pattern=STATUTS_PATTERN),
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(responsable_only),
) -> Response:
    """The tracking table as CSV, with =,+,-,@ cells neutralised (TB-10)."""
    csv_text = service.export_csv(
        session,
        route_code=route,
        statut=statut,
        responsable_id=responsable_id,
        date_from=date_from,
        date_to=date_to,
    )
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="interventions.csv"'},
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=InterventionOut,
    summary="Créer une intervention depuis une recommandation validée",
)
def create_intervention(
    payload: InterventionCreateIn,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Only from a validated recommendation; one active intervention per one."""
    try:
        item = service.create_intervention(
            session,
            payload.recommandation_id,
            current_user,
            priorite=payload.priorite,
            cout_estime=payload.cout_estime,
            responsable_id=payload.responsable_id,
        )
    except (service.InterventionError, service.NotResponsable) as error:
        raise _http_error(error) from error
    session.commit()
    return item


@router.get("", response_model=InterventionPage, summary="Lister les interventions")
def list_interventions(
    route: str | None = None,
    statut: str | None = Query(None, pattern=STATUTS_PATTERN),
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    """Paginated tracking table with the TB-08 filters."""
    items, total = service.list_interventions(
        session,
        route_code=route,
        statut=statut,
        responsable_id=responsable_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/{intervention_id}",
    response_model=InterventionOut,
    summary="Détail d'une intervention",
)
def get_intervention(
    intervention_id: int,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    item = service.get_intervention(session, intervention_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Intervention introuvable")
    return item


@router.get(
    "/{intervention_id}/history",
    response_model=HistoryPage,
    summary="Historique d'une intervention",
)
def get_history(
    intervention_id: int,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    items = service.get_history(session, intervention_id)
    if items is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Intervention introuvable")
    return {"items": items}


@router.get(
    "/{intervention_id}/avant-apres",
    response_model=AvantApresOut,
    summary="Étoiles avant/après et score de référence",
)
def get_avant_apres(
    intervention_id: int,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    item = service.get_avant_apres(session, intervention_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Intervention introuvable")
    return item


@router.patch(
    "/{intervention_id}",
    response_model=InterventionOut,
    summary="Modifier une intervention et la faire avancer",
)
def update_intervention(
    intervention_id: int,
    payload: InterventionPatchIn,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Edit fields and/or move to the immediate next status; `terminee` closes it."""
    try:
        item = service.update_intervention(
            session,
            intervention_id,
            current_user,
            priorite=payload.priorite,
            cout_estime=payload.cout_estime,
            responsable_id=payload.responsable_id,
            statut=payload.statut,
        )
    except (service.InterventionError, service.NotResponsable) as error:
        raise _http_error(error) from error
    session.commit()
    return item
