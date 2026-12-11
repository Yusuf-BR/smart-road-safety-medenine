"""Segment, layer and methodology endpoints (Prompt 05).

Routers only validate, call a service and return. Every route requires an
authenticated user; the minimum role is `citoyen` for the read routes.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.security import require_role
from app.models import Utilisateur
from app.schemas.segments import (
    LayerPage,
    MethodologyOut,
    RoutePage,
    SegmentCollection,
    SegmentDetailOut,
)
from app.services import segments as segments_service
from app.services.legend import LAYER_IDS, METHODOLOGY, build_layer_catalog
from app.services.risk import load_parameters

router = APIRouter(tags=["segments"])

authenticated = require_role("admin", "responsable", "citoyen")


@router.get("/routes", response_model=RoutePage, summary="Lister les axes routiers")
def list_routes(
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """The six axes with itinerary count, length, segment count and source."""
    return {"items": segments_service.list_routes(session)}


@router.get(
    "/segments",
    response_model=SegmentCollection,
    summary="Segments en GeoJSON pour une couche",
)
def list_segments(
    route: str | None = None,
    layer: str = Query("score_risque", description="Couche affichée"),
    classe: int | None = Query(None, ge=1, le=5),
    bbox: str | None = Query(None, description="minx,miny,maxx,maxy"),
    limit: int = Query(2000, ge=1, le=2000),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """A GeoJSON FeatureCollection, filtered and paginated (one SQL query)."""
    if layer not in LAYER_IDS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"couche inconnue : {layer}",
        )
    try:
        bounding_box = segments_service.parse_bbox(bbox) if bbox else None
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
    return segments_service.list_segments(
        session,
        route_code=route,
        layer=layer,
        classe=classe,
        bbox=bounding_box,
        limit=limit,
        offset=offset,
    )


@router.get("/segments/export.csv", summary="Exporter la vue des segments en CSV")
def export_segments_csv(
    route: str | None = None,
    layer: str = Query("score_risque", description="Couche affichée"),
    classe: int | None = Query(None, ge=1, le=5),
    bbox: str | None = Query(None, description="minx,miny,maxx,maxy"),
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(authenticated),
) -> Response:
    """The current segment view as CSV (CA-11), with injection-safe cells."""
    if layer not in LAYER_IDS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"couche inconnue : {layer}",
        )
    try:
        bounding_box = segments_service.parse_bbox(bbox) if bbox else None
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error)) from error
    csv_text = segments_service.export_csv(
        session,
        route_code=route,
        layer=layer,
        classe=classe,
        bbox=bounding_box,
    )
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="segments.csv"'},
    )


@router.get(
    "/segments/{segment_id}",
    response_model=SegmentDetailOut,
    summary="Fiche d'un segment",
)
def get_segment(
    segment_id: int,
    session: Session = Depends(get_session),
    current_user: Utilisateur = Depends(authenticated),
) -> dict:
    """Segment sheet. Citizens get the score class and colour only, no number."""
    include_score = current_user.role in ("admin", "responsable")
    detail = segments_service.get_segment_detail(session, segment_id, include_score)
    if detail is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Segment introuvable")
    return detail


@router.get(
    "/layers",
    response_model=LayerPage,
    summary="Couches, légendes et messages d'usage",
)
def list_layers(
    session: Session = Depends(get_session),
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """The seven map layers with their legend and usage message (CR-04, CR-06)."""
    params = load_parameters(session)
    return {"items": build_layer_catalog(session, params)}


@router.get(
    "/meta/methodology",
    response_model=MethodologyOut,
    summary="Textes méthodologiques de l'interface",
)
def methodology(
    _: Utilisateur = Depends(authenticated),
) -> dict:
    """Banner (CR-10), under-reporting note (CR-12) and mention (CR-03)."""
    return METHODOLOGY
