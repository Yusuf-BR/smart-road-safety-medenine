"""Schemas of the risk endpoints (CR-03, CR-04)."""

from datetime import datetime

from pydantic import BaseModel, Field


class RiskFactorOut(BaseModel):
    """One explainable factor: weight, raw value, normalised value, points."""

    key: str
    libelle: str
    poids_nominal: float
    poids_effectif: float
    valeur_brute: float | int | None = None
    valeur_normalisee: float | None = None
    contribution: float
    statut: str


class RiskSummaryOut(BaseModel):
    """One row of GET /risk/segments."""

    segment_id: int
    segment_code: str
    route: str
    pk_debut: str
    score: int
    classe: str
    classe_label: str | None = None
    color: str | None = None
    donnees_incompletes: bool
    version_formule: str
    date: datetime | None = None


class RiskPageOut(BaseModel):
    """Paginated risk list."""

    items: list[RiskSummaryOut]
    total: int
    limit: int
    offset: int


class RiskDetailOut(BaseModel):
    """Full explainability payload of GET /risk/segments/{id} (AR-09)."""

    segment_id: int
    segment_code: str
    route: str
    score: int
    classe: str
    classe_label: str
    color: str
    donnees_incompletes: bool
    version_formule: str
    mention: str
    date: datetime | None = None
    facteurs: list[RiskFactorOut]


class RecomputeOut(BaseModel):
    """Result of POST /risk/recompute."""

    segments: int
    classes: dict[str, int]
    donnees_incompletes: int
    duration_ms: int = Field(ge=0)
    version_formule: str
    route: str | None = None
