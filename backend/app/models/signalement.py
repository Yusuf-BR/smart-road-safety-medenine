"""Citizen reports (CR-14). A report never updates iRAP attributes or stars."""

from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import CATEGORIES_SIGNALEMENT, STATUTS_SIGNALEMENT, sql_in


class Signalement(Base):
    """A citizen report: category, description, optional photo, point, status."""

    __tablename__ = "signalement"
    __table_args__ = (
        CheckConstraint(f"categorie IN {sql_in(CATEGORIES_SIGNALEMENT)}", name="ck_signalement_categorie"),
        CheckConstraint(f"statut IN {sql_in(STATUTS_SIGNALEMENT)}", name="ck_signalement_statut"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id"))
    categorie: Mapped[str] = mapped_column(String(30))
    description: Mapped[str] = mapped_column(Text)
    photo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # WGS84 point, GiST index created by GeoAlchemy2.
    point: Mapped[object] = mapped_column(Geometry("POINT", srid=4326))
    segment_id: Mapped[int | None] = mapped_column(
        ForeignKey("segment.id", ondelete="SET NULL"), nullable=True
    )
    statut: Mapped[str] = mapped_column(String(20), default="en_attente")
    motif_rejet: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    date_maj: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
