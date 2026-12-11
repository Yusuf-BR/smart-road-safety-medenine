"""Shared response schemas."""

from datetime import date as date_type

from pydantic import BaseModel


class SourceOut(BaseModel):
    """Provenance of a dataset (CR-09)."""

    nom: str
    date: date_type | None = None
    version: str
    demo: bool
