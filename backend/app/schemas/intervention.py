"""Schemas of the intervention endpoints (Module 5, Prompt 07)."""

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
