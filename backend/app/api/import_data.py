"""Segment import endpoint (Prompt 05, Part 4). Admin only, CR-09."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.imports import ImportOut
from app.services import import_attributes as attribute_service
from app.services import import_segments as import_service

router = APIRouter(prefix="/import", tags=["import"])

admin_only = require_role("admin")


@router.post(
    "/segments",
    response_model=ImportOut,
    summary="Importer des segments (CSV ou GeoJSON)",
)
def import_segments(
    file: UploadFile = File(...),
    source_nom: str = Form(...),
    source_date: str = Form(...),
    source_version: str = Form(...),
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(admin_only),
) -> dict:
    """Validate each row, upsert valid segments, journal the import (CR-09).

    Stars and `segment_attribut` are never touched (CR-02, CR-14).
    """
    content = file.file.read(import_service.MAX_IMPORT_BYTES + 1)
    try:
        result = import_service.import_segments(
            session,
            content,
            filename=file.filename,
            source_nom=source_nom,
            source_date=source_date,
            source_version=source_version,
            utilisateur_id=user.id,
        )
    except import_service.TooLarge as error:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(error)) from error
    except import_service.InvalidImport as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
    session.commit()
    return result


@router.post(
    "/segment-attributes",
    response_model=ImportOut,
    summary="Importer des attributs de segments (CSV ou GeoJSON)",
)
def import_segment_attributes(
    file: UploadFile = File(...),
    source_nom: str = Form(...),
    source_date: str = Form(...),
    source_version: str = Form(...),
    session: Session = Depends(get_session),
    user: Utilisateur = Depends(admin_only),
) -> dict:
    """Update `segment_attribut` only; stars and segment speeds are untouched."""
    content = file.file.read(attribute_service.MAX_IMPORT_BYTES + 1)
    try:
        result = attribute_service.import_attributes(
            session,
            content,
            filename=file.filename,
            source_nom=source_nom,
            source_date=source_date,
            source_version=source_version,
            utilisateur_id=user.id,
        )
    except attribute_service.TooLarge as error:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, str(error)) from error
    except attribute_service.InvalidImport as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
    session.commit()
    return result
