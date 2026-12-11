"""Schemas of the citizen-report endpoints (Prompt 06)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReportStatusIn(BaseModel):
    """Body of PATCH /reports/{id}/status. A rejection needs a motif."""

    model_config = ConfigDict(extra="forbid")

    statut: Literal["valide", "rejete", "en_cours", "resolu"]
    motif: str | None = Field(default=None, max_length=1000)


class ReportCategoryOut(BaseModel):
    key: str
    label: str
    famille_irap: str
    ids_exemple: list[int]


class ReportCategoryPage(BaseModel):
    items: list[ReportCategoryOut]


class ReportNoticeOut(BaseModel):
    consentement: str
    avertissement_photos: str
    loi: str
    donnees_minimales: str


class ReportPointOut(BaseModel):
    lon: float
    lat: float


class ReportOut(BaseModel):
    """One citizen report with its attachment and status."""

    id: int
    utilisateur_id: int
    categorie: str
    description: str
    statut: str
    motif_rejet: str | None = None
    point: ReportPointOut
    segment_id: int | None = None
    segment_code: str | None = None
    route: str | None = None
    distance_rattachement_m: float | None = None
    doublon_de_id: int | None = None
    has_photo: bool
    valide_par: int | None = None
    valide_le: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ReportPage(BaseModel):
    items: list[ReportOut]
    total: int
    limit: int
    offset: int


class PhotoDeleteOut(BaseModel):
    id: int
    has_photo: bool


class AlertOut(BaseModel):
    id: int
    segment_id: int
    segment_code: str
    route: str
    signalement_id: int
    categorie: str
    famille_irap: str
    statut: str
    created_at: datetime | None = None


class AlertPage(BaseModel):
    items: list[AlertOut]
    total: int
    limit: int
    offset: int
