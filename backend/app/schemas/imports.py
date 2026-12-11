"""Response schemas of the import endpoints (Prompt 05/07)."""

from pydantic import BaseModel


class ImportRowErrorOut(BaseModel):
    ligne: int
    raison: str


class ImportOut(BaseModel):
    inserted: int
    updated: int
    rejected: int
    errors: list[ImportRowErrorOut]
    valid_ratio: float
    source_id: int
    # Only the attribute import asks for a recompute.
    recompute_required: bool | None = None
