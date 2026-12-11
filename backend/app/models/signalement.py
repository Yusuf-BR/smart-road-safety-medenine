"""Citizen reports (CR-14) and the alerts they raise on a segment.

A report is a citizen observation. It never updates iRAP attributes or stars:
a validated report only creates one alert on the segment (`alerte_segment`) and
feeds the "validated reports" factor of the decision-support score (CR-14).
"""

from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import CATEGORIES_SIGNALEMENT, STATUTS_SIGNALEMENT, sql_in

STATUTS_ALERTE = ("active", "traitee")


class Signalement(Base):
    """A citizen report: category, description, optional photo, point, status."""

    __tablename__ = "signalement"
    __table_args__ = (
        CheckConstraint(
            f"categorie IN {sql_in(CATEGORIES_SIGNALEMENT)}", name="ck_signalement_categorie"
        ),
        CheckConstraint(f"statut IN {sql_in(STATUTS_SIGNALEMENT)}", name="ck_signalement_statut"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id"))
    categorie: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text)
    # Stored file name only (UUID), never the client file name.
    photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # WGS84 point, GiST index created by GeoAlchemy2.
    point: Mapped[object] = mapped_column(Geometry("POINT", srid=4326))
    segment_id: Mapped[int | None] = mapped_column(
        ForeignKey("segment.id", ondelete="SET NULL"), nullable=True
    )
    statut: Mapped[str] = mapped_column(String(20), default="en_attente")
    motif_rejet: Mapped[str | None] = mapped_column(Text, nullable=True)
    distance_rattachement_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    doublon_de_id: Mapped[int | None] = mapped_column(
        ForeignKey("signalement.id", ondelete="SET NULL"), nullable=True
    )
    valide_par: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id"), nullable=True
    )
    valide_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AlerteSegment(Base):
    """The alert raised on a segment by a validated report (CR-14).

    An alert is NOT an iRAP attribute: it does not change a Star Rating, a
    segment attribute or the segment speeds. One alert per report (unique).
    """

    __tablename__ = "alerte_segment"
    __table_args__ = (
        UniqueConstraint("signalement_id", name="uq_alerte_signalement"),
        CheckConstraint(f"statut IN {sql_in(STATUTS_ALERTE)}", name="ck_alerte_statut"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segment.id", ondelete="CASCADE"))
    signalement_id: Mapped[int] = mapped_column(
        ForeignKey("signalement.id", ondelete="CASCADE")
    )
    categorie: Mapped[str] = mapped_column(String(30))
    famille_irap: Mapped[str] = mapped_column(String(200))
    statut: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
