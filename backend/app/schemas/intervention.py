"""Schemas of the intervention endpoints (Module 5, Prompt 07)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Priorite = Literal["haute", "moyenne", "basse"]
StatutIntervention = Literal["a_planifier", "planifiee", "en_cours", "terminee"]


class InterventionCreateIn(BaseModel):
    """Create an intervention from a validated recommendation."""

    model_config = ConfigDict(extra="forbid")

    recommandation_id: int
    priorite: Priorite | None = None
    cout_estime: float | None = Field(default=None, ge=0)
    responsable_id: int | None = None


class InterventionPatchIn(BaseModel):
    """Edit fields and/or move to the immediate next status."""

    model_config = ConfigDict(extra="forbid")

    priorite: Priorite | None = None
    cout_estime: float | None = Field(default=None, ge=0)
    responsable_id: int | None = None
    statut: StatutIntervention | None = None


class DangerOut(BaseModel):
    regle: str
    justification: str


class CounterMeasureOut(BaseModel):
    id_irap: int
    libelle: str
    unite: str


class ResponsableOut(BaseModel):
    id: int
    nom: str
    email: str


class InterventionOut(BaseModel):
    """One intervention with the joined tracking data (TB-02)."""

    id: int
    recommandation_id: int
    titre: str | None = None
    segment_id: int
    segment_code: str
    route: str
    danger: DangerOut
    contre_mesure: CounterMeasureOut | None = None
    priorite: str
    priorite_label: str | None = None
    cout_estime: float | None = None
    responsable: ResponsableOut | None = None
    statut: str
    statut_label: str | None = None
    score_avant: float | None = None
    date_debut: date | None = None
    date_cloture: datetime | None = None
    recodification_recommandee: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


class InterventionPage(BaseModel):
    items: list[InterventionOut]
    total: int
    limit: int
    offset: int


class HistoryEntryOut(BaseModel):
    id: int
    ancienne_valeur: str | None = None
    nouvelle_valeur: str | None = None
    utilisateur_id: int | None = None
    utilisateur_nom: str | None = None
    date: datetime | None = None


class HistoryPage(BaseModel):
    items: list[HistoryEntryOut]


class AvantApresStarOut(BaseModel):
    nombre_etoiles: int
    source: str
    date_codage: date | None = None


class AvantApresUsagerOut(BaseModel):
    usager: str
    avant: AvantApresStarOut | None = None
    apres: AvantApresStarOut | None = None


class AvantApresOut(BaseModel):
    intervention_id: int
    segment_id: int
    segment_code: str
    route: str
    stars: list[AvantApresUsagerOut]
    score_avant: float | None = None
    score_actuel: float | None = None
    mention: str
    note: str
