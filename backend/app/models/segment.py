"""Routes and segments (CR-01, CR-05) plus the CR-02 star rows."""

from datetime import date

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import PERIODES, USAGERS, sql_in


class Route(Base):
    """A road axis: RN1, RN19, RL941, RR108, RR117, RR118."""

    __tablename__ = "route"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    nom: Mapped[str] = mapped_column(String(160))
    classe: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(String(400), nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))


class Segment(Base):
    """A reference segment.

    CR-01: a 100 m segment with a stable code and PK start/end. When 100 m
    segmentation is not possible, `segmente_100m = false` ("non segmenté à 100 m").
    PK values are stored as integer metres (452100 means PK 452+100) so that
    contiguity is an exact integer comparison. `pk_label` formats them for the UI.
    """

    __tablename__ = "segment"
    __table_args__ = (
        CheckConstraint("pk_fin > pk_debut", name="ck_segment_pk"),
        UniqueConstraint("code", name="uq_segment_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(24))
    route_id: Mapped[int] = mapped_column(ForeignKey("route.id"))
    pk_debut: Mapped[int] = mapped_column(Integer)
    pk_fin: Mapped[int] = mapped_column(Integer)
    longueur: Mapped[float] = mapped_column(Float)
    # CR-01: LineString in WGS84. GeoAlchemy2 creates a GiST index by default.
    geometrie: Mapped[object] = mapped_column(Geometry("LINESTRING", srid=4326))
    vitesse_limite: Mapped[int] = mapped_column(Integer)
    # CR-05 input: V85 measured by the radar study (Table 2), stored separately.
    vitesse_v85: Mapped[int] = mapped_column(Integer)
    segmente_100m: Mapped[bool] = mapped_column(Boolean, default=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))

    @property
    def pk_label(self) -> str:
        """Human PK label, for example "452+100"."""
        return f"{self.pk_debut // 1000}+{self.pk_debut % 1000:03d}"


class SegmentAttribut(Base):
    """One-to-one segment attributes needed by recommendation rules RG-01..RG-12.

    Decision D2. Values are imported or demo data, never derived from stars.
    `risque_collectif` belongs to the law/awareness layer (CR-06), separate from
    the infrastructure risk density.
    """

    __tablename__ = "segment_attribut"

    segment_id: Mapped[int] = mapped_column(
        ForeignKey("segment.id", ondelete="CASCADE"), primary_key=True
    )
    obstacle_lateral_lt5m: Mapped[bool] = mapped_column(Boolean, default=False)
    courbe_vitesse_gt80: Mapped[bool] = mapped_column(Boolean, default=False)
    accotement_non_revetu: Mapped[bool] = mapped_column(Boolean, default=False)
    glissiere_queue_de_carpe: Mapped[bool] = mapped_column(Boolean, default=False)
    carrefour_T_tag_droite: Mapped[bool] = mapped_column(Boolean, default=False)
    traversee_pieton_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    pieton_sans_trottoir_gt40: Mapped[bool] = mapped_column(Boolean, default=False)
    zone_urbaine_etroite: Mapped[bool] = mapped_column(Boolean, default=False)
    marquage_degrade: Mapped[bool] = mapped_column(Boolean, default=False)
    passage_pieton_non_eclaire: Mapped[bool] = mapped_column(Boolean, default=False)
    route_3_voies_illisible: Mapped[bool] = mapped_column(Boolean, default=False)
    densite_accidents_fsi_km_an: Mapped[float] = mapped_column(Float, default=0.0)
    risque_collectif: Mapped[float] = mapped_column(Float, default=0.0)
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))


class Etoiles(Base):
    """Star Rating per segment, user type and period — imported data only (CR-02).

    Stars are never computed by the platform. `periode` supports before/after
    evaluation of works.
    """

    __tablename__ = "etoiles"
    __table_args__ = (
        UniqueConstraint("segment_id", "usager", "periode", name="uq_etoiles_segment_usager_periode"),
        CheckConstraint(f"usager IN {sql_in(USAGERS)}", name="ck_etoiles_usager"),
        CheckConstraint(f"periode IN {sql_in(PERIODES)}", name="ck_etoiles_periode"),
        CheckConstraint("nombre_etoiles BETWEEN 1 AND 5", name="ck_etoiles_valeur"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segment.id", ondelete="CASCADE"))
    usager: Mapped[str] = mapped_column(String(20))
    nombre_etoiles: Mapped[int] = mapped_column(Integer)
    periode: Mapped[str] = mapped_column(String(10))
    date_codage: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(120))
    source_id: Mapped[int] = mapped_column(ForeignKey("source_donnee.id"))
