"""Risk endpoints: recompute, list, explain (module 4)."""

from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.risk import RecomputeOut, RiskDetailOut, RiskPageOut
from app.services import risk as risk_service

router = APIRouter(prefix="/risk", tags=["risque"])

risk_readers = require_role("admin", "responsable")


@router.post(
    "/recompute",
    response_model=RecomputeOut,
    summary="Recalculer l'indicateur d'aide à la décision",
)
def recompute(
    route: str | None = Query(None, description="Code de route, par exemple RN1"),
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(risk_readers),
) -> dict:
    """Recompute all segments (or one route) and store one current row each."""
    start = perf_counter()
    summary = risk_service.compute_all(session, route_code=route, utilisateur_id=user.id)
    session.commit()
    return {**summary, "duration_ms": int((perf_counter() - start) * 1000)}


@router.get(
    "/segments",
    response_model=RiskPageOut,
    summary="Lister les scores par segment",
)
def list_risks(
    route: str | None = None,
    classe: str | None = Query(None, pattern="^(vert|jaune|orange|rouge|noir)$"),
    donnees_incompletes: bool | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(risk_readers),
) -> dict:
    """Paginated risks, sorted by score descending."""
    items, total = risk_service.list_risks(
        session,
        route_code=route,
        classe=classe,
        donnees_incompletes=donnees_incompletes,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/segments/{segment_id}",
    response_model=RiskDetailOut,
    summary="Explication complète du score d'un segment",
)
def risk_detail(
    segment_id: int,
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(risk_readers),
) -> dict:
    """Every factor, its weight, its value and its contribution (AR-09)."""
    row = risk_service.get_risk(session, segment_id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Score non calculé pour ce segment")
    risk, segment, route_code = row
    detail = risk.detail_facteurs or {}
    return {
        "segment_id": segment.id,
        "segment_code": segment.code,
        "route": route_code,
        "score": risk.score,
        "classe": risk.classe,
        "classe_label": detail.get("classe_label", ""),
        "color": detail.get("color", ""),
        "donnees_incompletes": detail.get("donnees_incompletes", False),
        "version_formule": risk.version_formule,
        "mention": detail.get("mention", ""),
        "date": risk.date,
        "facteurs": detail.get("facteurs", []),
    }
