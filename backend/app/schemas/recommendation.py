"""Schemas of the recommendation endpoints (CR-08, CR-11)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CounterMeasureOut(BaseModel):
    """Primary countermeasure of a recommendation."""

    id_irap: int
    libelle: str
    unite: str
    duree_service: int
    cout_ttc: float | None = None


class RecommendationOut(BaseModel):
    """One recommendation with its justification, cost and reference BCR."""

    id: int
    segment_id: int
    segment_code: str
    route: str
    regle: str
    justification: str
    statut: str
    score: float | None = None
    contre_mesure: CounterMeasureOut | None = None
    alternatives: list[str] = Field(default_factory=list)
    cout_estime: float | None = None
    bcr: int | None = None
    bcr_label: str
    qualifie: bool
    valide_par: int | None = None
    date: datetime | None = None


class RecommendationPageOut(BaseModel):
    """Paginated recommendation list."""

    items: list[RecommendationOut]
    total: int
    limit: int
    offset: int


class RecommendationGenerateOut(BaseModel):
    """Result of POST /recommendations/generate."""

    created: int
    skipped: int


class RecommendationPatchIn(BaseModel):
    """Validation body. `motif` is required for a rejection."""

    model_config = ConfigDict(extra="forbid")

    statut: Literal["validee", "rejetee"]
    motif: str | None = Field(default=None, max_length=500)


class RecommendationStatusOut(BaseModel):
    """Answer of PATCH /recommendations/{id}."""

    id: int
    statut: str
    valide_par: int | None = None
