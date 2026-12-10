"""Aggregated accident data (CR-12) and the internal decision-support score (CR-03)."""

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AccidentAgrege(Base):
    """Accidents aggregated per segment and year.

    The raw reports are under-reported (CR-12); this table never replaces them.
    """

    __tablename__ = "accident_agrege"
    __table_args__ = (UniqueConstraint("segment_id", "annee", name="uq_accident_segment_annee"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segment.id", ondelete="CASCADE"))
    annee: Mapped[int] = mapped_column(Integer)
    nb_deces: Mapped[int] = mapped_column(Integer, default=0)
    nb_blesses_graves: Mapped[int] = mapped_column(Integer, default=0)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))


class Risque(Base):
    """Internal 0-100 decision-support indicator (CR-03, CR-04).

    Never a Star Rating and never an accident probability. Label in the UI:
    "indicateur d'aide à la décision".
    """

    __tablename__ = "risque"
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND 100", name="ck_risque_score"),
        CheckConstraint(
            "classe IN ('vert', 'jaune', 'orange', 'rouge', 'noir')",
            name="ck_risque_classe",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segment.id", ondelete="CASCADE"))
    score: Mapped[float] = mapped_column(Float)
    classe: Mapped[str] = mapped_column(String(10))
    detail_facteurs: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    version_formule: Mapped[str] = mapped_column(String(20))
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
