"""Recommendation endpoints: generation, list, human validation (CR-11)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.recommendation import (
    RecommendationGenerateOut,
    RecommendationPageOut,
    RecommendationPatchIn,
    RecommendationStatusOut,
)
from app.services import recommandations as service

router = APIRouter(prefix="/recommendations", tags=["recommandations"])

readers = require_role("admin", "responsable")
responsable_only = require_role("responsable")


@router.post(
    "/generate",
    response_model=RecommendationGenerateOut,
    summary="Générer les recommandations à partir des règles",
)
def generate(
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Run RG-01..RG-12 on computed segments. Never creates a validated row."""
    result = service.generate_recommendations(session, utilisateur_id=user.id)
    session.commit()
    return result


@router.get("", response_model=RecommendationPageOut, summary="Lister les recommandations")
def list_recommendations(
    route: str | None = None,
    statut: str | None = Query(None, pattern="^(proposee|validee|rejetee)$"),
    regle: str | None = Query(None, pattern="^RG-(0[1-9]|1[0-2])$"),
    segment_id: int | None = None,
    sort: str | None = Query(None, pattern="^priorite$"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(readers),
) -> dict:
    """Filtered list. `sort=priorite` orders by score then BCR, both descending."""
    items, total = service.list_recommendations(
        session,
        route_code=route,
        statut=statut,
        regle=regle,
        segment_id=segment_id,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.patch(
    "/{recommendation_id}",
    status_code=status.HTTP_200_OK,
    response_model=RecommendationStatusOut,
    summary="Valider ou rejeter une recommandation",
)
def patch_recommendation(
    recommendation_id: int,
    payload: RecommendationPatchIn,
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(responsable_only),
) -> dict:
    """Human validation only (CR-11). A rejection needs a motif."""
    try:
        recommendation = service.update_status(
            session,
            recommendation_id,
            payload.statut,
            user,
            motif=payload.motif,
        )
        session.commit()
    except service.NotResponsable as error:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(error)) from error
    except service.RecommendationNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except service.InvalidTransition as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except service.MissingMotif as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
    return {
        "id": recommendation.id,
        "statut": recommendation.statut,
        "valide_par": recommendation.valide_par,
    }
