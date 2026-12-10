"""Countermeasure catalogue (CR-08) and the reference iRAP plan (Table 5)."""

from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class ContreMesure(Base):
    """Catalogue row from Annex A: iRAP id, label, unit, service life, TTC price."""

    __tablename__ = "contre_mesure"
    __table_args__ = (UniqueConstraint("id_irap", name="uq_contre_mesure_id_irap"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    id_irap: Mapped[int] = mapped_column(Integer)
    libelle: Mapped[str] = mapped_column(String(200))
    unite: Mapped[str] = mapped_column(String(30))
    duree_service: Mapped[int] = mapped_column(Integer)
    # Some catalogue rows have no price (Annex A, ID 56) -> null, never 0.
    cout_ttc: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))


class PlanReferenceIrap(Base):
    """The 15 lines of the reference plan printed in the report (Table 5).

    Quantities and money are transcribed once, in the seed, from the report.
    `rang` is the line number 1..15 and is the natural key.
    """

    __tablename__ = "plan_reference_irap"
    __table_args__ = (UniqueConstraint("rang", name="uq_plan_reference_rang"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rang: Mapped[int] = mapped_column(Integer)
    libelle: Mapped[str] = mapped_column(String(200))
    quantite: Mapped[float] = mapped_column(Numeric(10, 2))
    unite: Mapped[str] = mapped_column(String(20))
    fsi: Mapped[int] = mapped_column(Integer)
    pv_benefice_dt: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    cout_dt: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    bcr: Mapped[int] = mapped_column(Integer)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))
