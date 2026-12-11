"""Schemas of the parameter endpoints (CR-07)."""

from datetime import datetime

from pydantic import BaseModel, Field


class ParameterOut(BaseModel):
    """One current parameter with its version."""

    cle: str
    valeur: str
    version: int
    modifie_par: int | None = None
    date: datetime | None = None


class ParameterListOut(BaseModel):
    """All current parameters."""

    items: list[ParameterOut]


class ParameterPatchIn(BaseModel):
    """New value of a parameter. A new version is created, never an update."""

    valeur: str | int | float = Field(description="Nouvelle valeur")


class ParameterPatchOut(BaseModel):
    """Result of PATCH /parameters/{cle}."""

    cle: str
    valeur: str
    version: int
    recompute_required: bool
