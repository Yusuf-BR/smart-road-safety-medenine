"""Schemas of the citizen-report endpoints (Prompt 06)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReportStatusIn(BaseModel):
    """Body of PATCH /reports/{id}/status. A rejection needs a motif."""

    model_config = ConfigDict(extra="forbid")

    statut: Literal["valide", "rejete", "en_cours", "resolu"]
    motif: str | None = Field(default=None, max_length=1000)
