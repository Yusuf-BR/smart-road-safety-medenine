"""Recommendations (CR-11) and interventions (module 5)."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import STATUTS_INTERVENTION, STATUTS_RECOMMANDATION, sql_in


class Recommandation(Base):
    """A rule output for one segment.

    CR-11: `statut` can be "validee" only with `valide_par` set to a responsable.
    """

    __tablename__ = "recommandation"
    __table_args__ = (
        CheckConstraint(f"statut IN {sql_in(STATUTS_RECOMMANDATION)}", name="ck_recommandation_statut"),
        CheckConstraint(
            "(statut <> 'validee') OR (valide_par IS NOT NULL)",
            name="ck_recommandation_validation_humaine",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segment.id", ondelete="CASCADE"))
    # RG-12 has no priced countermeasure -> null.
    contre_mesure_id: Mapped[int | None] = mapped_column(
        ForeignKey("contre_mesure.id"), nullable=True
    )
    regle: Mapped[str] = mapped_column(String(10))
    justification: Mapped[str] = mapped_column(Text)
    statut: Mapped[str] = mapped_column(String(20), default="proposee")
    valide_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"), nullable=True)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Intervention(Base):
    """A planned action derived from a validated recommendation."""

    __tablename__ = "intervention"
    __table_args__ = (
        CheckConstraint(f"statut IN {sql_in(STATUTS_INTERVENTION)}", name="ck_intervention_statut"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recommandation_id: Mapped[int] = mapped_column(ForeignKey("recommandation.id"))
    priorite: Mapped[int] = mapped_column(Integer)
    cout_estime: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    responsable_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"), nullable=True)
    statut: Mapped[str] = mapped_column(String(20), default="a_planifier")
    date_debut: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
