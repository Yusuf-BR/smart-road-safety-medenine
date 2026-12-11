"""Response schemas of the routes, segments, layers and methodology endpoints."""

from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import SourceOut


class RouteOut(BaseModel):
    """One road axis with its counts and source."""

    id: int
    code: str
    nom: str
    classe: str
    description: str | None = None
    nb_itineraires: int
    nb_segments: int
    longueur_totale_m: float
    source: SourceOut | None = None


class RoutePage(BaseModel):
    items: list[RouteOut]


class SegmentGeometry(BaseModel):
    """GeoJSON LineString geometry (WGS84)."""

    type: str
    coordinates: list[list[float]]


class SegmentProperties(BaseModel):
    """Properties of one segment feature, for the selected layer."""

    id: int
    route_code: str
    pk_debut: str
    pk_fin: str
    longueur_m: float
    vitesse_limite: int
    v85: int
    vitesse_retenue: int | None = None
    segmente_100m: bool
    value: int | float | None = None
    classe: int | str
    classe_label: str
    color: str | None = None
    source: SourceOut | None = None


class SegmentFeature(BaseModel):
    type: Literal["Feature"]
    geometry: SegmentGeometry
    properties: SegmentProperties


class SegmentCollection(BaseModel):
    """GeoJSON FeatureCollection returned by GET /segments."""

    type: Literal["FeatureCollection"]
    features: list[SegmentFeature]


class CentroidOut(BaseModel):
    lon: float
    lat: float


class SegmentAttributesOut(BaseModel):
    """The safety attributes of a segment (extension D2)."""

    obstacle_lateral_lt5m: bool
    courbe_vitesse_gt80: bool
    accotement_non_revetu: bool
    glissiere_queue_de_carpe: bool
    carrefour_T_tag_droite: bool
    traversee_pieton_m: float | None = None
    pieton_sans_trottoir_gt40: bool
    zone_urbaine_etroite: bool
    marquage_degrade: bool
    passage_pieton_non_eclaire: bool
    route_3_voies_illisible: bool
    densite_accidents_fsi_km_an: float
    risque_collectif: float
    source: SourceOut | None = None


class SegmentStarOut(BaseModel):
    """One imported Star Rating row for a segment (CR-02)."""

    usager: str
    periode: str
    nombre_etoiles: int
    source: str
    date_codage: date | None = None
    source_donnee: SourceOut | None = None


class SegmentScoreOut(BaseModel):
    """Score class and colour; the number is only present for staff."""

    classe: str
    classe_label: str
    color: str | None = None
    valeur: int | None = None
    lien: str | None = None
    version_formule: str | None = None


class SegmentDetailOut(BaseModel):
    """The segment sheet returned by GET /segments/{id}."""

    id: int
    code: str
    route: str
    pk_debut: str
    pk_fin: str
    longueur_m: float
    vitesse_limite: int
    v85: int
    vitesse_retenue: int | None = None
    segmente_100m: bool
    centroid: CentroidOut
    stars: list[SegmentStarOut]
    attributs: SegmentAttributesOut | None = None
    sources: list[SourceOut]
    donnees_demo: bool
    score: SegmentScoreOut


class LegendItemOut(BaseModel):
    classe_index: int
    color: str
    label: str
    meaning: str


class LayerOut(BaseModel):
    """One map layer with its legend and usage message (CR-04, CR-06)."""

    id: str
    nom: str
    description: str
    source: SourceOut | None = None
    legend: list[LegendItemOut]
    message_usage: str


class LayerPage(BaseModel):
    items: list[LayerOut]


class MethodologyOut(BaseModel):
    """CR-10 banner, CR-12 note and CR-03 mention."""

    bandeau_infrastructure: str
    note_sous_declaration: str
    mention: str
