"""Users and data-source registry (CR-09)."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import ROLES, sql_in


class Utilisateur(Base):
    """A platform user. Three roles: admin, responsable, citoyen."""

    __tablename__ = "utilisateur"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    mot_de_passe_hache: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    actif: Mapped[bool] = mapped_column(default=True)
    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (CheckConstraint(f"role IN {sql_in(ROLES)}", name="ck_utilisateur_role"),)


class SourceDonnee(Base):
    """Provenance of an imported dataset: source, date, version (CR-09).

    Demo data always has "DEMO" in `nom` so it can never be mistaken for real data.
    """

    __tablename__ = "source_donnee"
    __table_args__ = (UniqueConstraint("nom", "version", name="uq_source_nom_version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(160))
    date: Mapped[date] = mapped_column(Date)
    version: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Historique(Base):
    """Traceability row written on every change of a versioned entity."""

    __tablename__ = "historique"

    id: Mapped[int] = mapped_column(primary_key=True)
    entite: Mapped[str] = mapped_column(String(60))
    identifiant: Mapped[str] = mapped_column(String(60))
    ancienne_valeur: Mapped[str | None] = mapped_column(Text, nullable=True)
    nouvelle_valeur: Mapped[str | None] = mapped_column(Text, nullable=True)
    utilisateur_id: Mapped[int | None] = mapped_column(nullable=True)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Parametre(Base):
    """Versioned economic and scoring parameter (CR-07).

    A change never updates a row: it inserts a new row with version + 1 and
    writes one `historique` row.
    """

    __tablename__ = "parametre"
    __table_args__ = (UniqueConstraint("cle", "version", name="uq_parametre_cle_version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cle: Mapped[str] = mapped_column(String(60))
    valeur: Mapped[str] = mapped_column(String(60))
    version: Mapped[int] = mapped_column(default=1)
    modifie_par: Mapped[int | None] = mapped_column(nullable=True)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
