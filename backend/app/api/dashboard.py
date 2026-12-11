"""Dashboard endpoint (Module 5, Prompt 07, TB-01..TB-08)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.dashboard import DashboardOut
from app.services.dashboard import DashboardError, build_kpis

router = APIRouter(prefix="/dashboard", tags=["tableau de bord"])

staff = require_role("admin", "responsable")

STATUTS_PATTERN = (
    "^(en_attente|valide|rejete|en_cours|resolu|a_planifier|planifiee|terminee)$"
)


@router.get(
    "/kpis",
    response_model=DashboardOut,
    summary="Indicateurs et graphiques du tableau de bord",
)
def kpis(
    route: str | None = None,
    statut: str | None = Query(None, pattern=STATUTS_PATTERN),
    responsable_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(staff),
) -> dict:
    """KPIs, stars share, charts, mention and sources in one response."""
    try:
        return build_kpis(
            session,
            route_code=route,
            statut=statut,
            responsable_id=responsable_id,
            date_from=date_from,
            date_to=date_to,
        )
    except DashboardError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)
        ) from error
