"""Recommendations (CR-11) and interventions (module 5)."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import (
    PRIORITES_INTERVENTION,
    STATUTS_INTERVENTION,
    STATUTS_RECOMMANDATION,
    sql_in,
)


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
    """A planned action derived from a validated recommendation (module 5).

    CR-11: an intervention exists only to carry out a human-validated
    recommendation. CR-02: closing it never changes a star; it only suggests a
    new VIDA recodification. One active intervention per recommendation.
    """

    __tablename__ = "intervention"
    __table_args__ = (
        CheckConstraint(f"statut IN {sql_in(STATUTS_INTERVENTION)}", name="ck_intervention_statut"),
        CheckConstraint(
            f"priorite IN {sql_in(PRIORITES_INTERVENTION)}", name="ck_intervention_priorite"
        ),
        # At most one non-finished intervention per recommendation.
        Index(
            "uq_intervention_active",
            "recommandation_id",
            unique=True,
            postgresql_where=text("statut <> 'terminee'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    recommandation_id: Mapped[int] = mapped_column(ForeignKey("recommandation.id"))
    titre: Mapped[str | None] = mapped_column(String(200), nullable=True)
    priorite: Mapped[str] = mapped_column(String(20), default="moyenne")
    # Null when the selected countermeasure has no TTC price (e.g. ID 56).
    cout_estime: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    responsable_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"), nullable=True)
    statut: Mapped[str] = mapped_column(String(20), default="a_planifier")
    # Score snapshot taken when the intervention is created.
    score_avant: Mapped[float | None] = mapped_column(Float, nullable=True)
    date_debut: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_cloture: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
