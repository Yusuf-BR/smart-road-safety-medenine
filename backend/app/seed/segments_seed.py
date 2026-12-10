"""Build the segment rows: real 100 m segments and coarse 1 km segments.

Only geometry and PK data are built here. Nothing about stars or risk.
"""

from dataclasses import dataclass

from app.seed import constants as C
from app.services.segmentation import (
    haversine_m,
    piece_midpoint,
    split_into_pieces,
)


@dataclass(frozen=True)
class SegmentRow:
    """One segment, ready to be inserted."""

    code: str
    route_code: str
    pk_debut: int
    pk_fin: int
    longueur: float
    ewkt: str
    vitesse_limite: int
    vitesse_v85: int
    segmente_100m: bool
    midpoint: tuple[float, float]


def to_ewkt(points: list[tuple[float, float]]) -> str:
    """LineString in EWKT, WGS84 (CR-01)."""
    coords = ", ".join(f"{lon:.6f} {lat:.6f}" for lon, lat in points)
    return f"SRID=4326;LINESTRING({coords})"


def speed_limit_for(route_code: str, midpoint: tuple[float, float]) -> int:
    """DEMO speed-limit rule.

    * 70 km/h on the RN1 Médenine–A1 link (2 to 6 km from Médenine);
    * 50 km/h within 2 km of an urban anchor;
    * 90 km/h elsewhere (rural default).
    """
    distance_medenine = haversine_m(midpoint, C.MEDENINE)
    if route_code == "RN1" and 2_000 <= distance_medenine <= 6_000:
        return C.SPEED_LIMIT_RN1_LINK
    nearest = min(haversine_m(midpoint, anchor) for anchor in C.URBAN_ANCHORS)
    if nearest < 2_000:
        return C.SPEED_LIMIT_URBAN
    return C.SPEED_LIMIT_RURAL


def build_coded_segments() -> list[SegmentRow]:
    """100 m segments over the real PK ranges of RN1, RN19 and RL941 (CR-01)."""
    rows: list[SegmentRow] = []
    for route_code, config in C.CODED_ROUTES.items():
        polyline = config["polyline"]
        first_pk = config["ranges"][0][0]
        for pk_start, pk_end, v85 in config["ranges"]:
            count = (pk_end - pk_start) // 100
            offset = pk_start - first_pk
            pieces = split_into_pieces(polyline, 100.0, count, offset)
            for index, piece in enumerate(pieces):
                pk_debut = pk_start + index * 100
                midpoint = piece_midpoint(polyline, offset + index * 100, 100.0)
                rows.append(
                    SegmentRow(
                        code=f"{route_code}-{pk_debut}",
                        route_code=route_code,
                        pk_debut=pk_debut,
                        pk_fin=pk_debut + 100,
                        longueur=100.0,
                        ewkt=to_ewkt(piece),
                        vitesse_limite=speed_limit_for(route_code, midpoint),
                        vitesse_v85=v85,
                        segmente_100m=True,
                        midpoint=midpoint,
                    )
                )
    return rows


def build_coarse_segments() -> list[SegmentRow]:
    """About 1 km segments for RR108, RR117 and RR118, not segmented at 100 m."""
    rows: list[SegmentRow] = []
    for section in C.COARSE_ROUTES:
        route_code = section["route"]
        polyline = section["polyline"]
        piece_m = 1000.0
        count = int(section["length_m"] // piece_m)
        pieces = split_into_pieces(polyline, piece_m, count)
        for index, piece in enumerate(pieces):
            pk_debut = index * 1000
            midpoint = piece_midpoint(polyline, index * piece_m, piece_m)
            rows.append(
                SegmentRow(
                    code=f"{route_code}-{section['section']}{index + 1:03d}",
                    route_code=route_code,
                    pk_debut=pk_debut,
                    pk_fin=pk_debut + 1000,
                    longueur=piece_m,
                    ewkt=to_ewkt(piece),
                    vitesse_limite=speed_limit_for(route_code, midpoint),
                    vitesse_v85=section["v85"],
                    segmente_100m=False,
                    midpoint=midpoint,
                )
            )
    return rows


def build_all_segments() -> list[SegmentRow]:
    """Coded segments first, then coarse ones. Order is stable."""
    return build_coded_segments() + build_coarse_segments()
