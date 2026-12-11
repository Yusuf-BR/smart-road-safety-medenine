"""Response schemas of the dashboard endpoint (TB-01..TB-08)."""

from pydantic import BaseModel

from app.schemas.common import SourceOut


class IndicatorsOut(BaseModel):
    segments_analyses: int
    segments_risque_eleve: int
    signalements_recus: int
    signalements_valides_ou_resolus: int
    interventions_par_statut: dict[str, int]
    interventions_total: int


class RouteStarsOut(BaseModel):
    """TB-06: length-weighted share of km at 3 stars or more, per period."""

    route: str
    avant_pct: float | None = None
    apres_pct: float | None = None
    unite: str
    source: SourceOut | None = None


class ClassChartItemOut(BaseModel):
    classe_index: int
    classe: str
    label: str
    color: str
    count: int


class CategoryChartItemOut(BaseModel):
    categorie: str
    label: str
    count: int


class StatusChartItemOut(BaseModel):
    statut: str
    statut_label: str
    count: int


class ChartsOut(BaseModel):
    segments_par_classe: list[ClassChartItemOut]
    signalements_par_categorie: list[CategoryChartItemOut]
    interventions_par_statut: list[StatusChartItemOut]


class DashboardOut(BaseModel):
    indicateurs: IndicatorsOut
    etoiles_par_route: list[RouteStarsOut]
    graphiques: ChartsOut
    mention: str
    sources: list[SourceOut]
