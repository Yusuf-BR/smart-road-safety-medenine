"""Public health endpoint. No role is required for it."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_session
from app.schemas import HealthResponse

router = APIRouter(tags=["système"])


@router.get("/health", response_model=HealthResponse, summary="État de l'API et de la base")
def health(session: Session = Depends(get_session)) -> HealthResponse:
    """Return API status and a simple database connectivity check."""
    database = "ok"
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:  # pragma: no cover - only when the database is down
        database = "indisponible"
    return HealthResponse(
        status="ok", database=database, app=settings.app_name, version=settings.app_version
    )
