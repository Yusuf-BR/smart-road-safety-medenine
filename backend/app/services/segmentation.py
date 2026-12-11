"""Geodesic helpers and reference segmentation (CR-01).

Pure functions, no database access. Coordinates are (lon, lat) tuples in
EPSG:4326. Distances use a spherical Earth model (radius 6 371 008.8 m), which
is accurate to a few centimetres over a 100 m segment — enough for DEMO
geometry.

CR-01: reference segmentation is 100 m, with a stable id and PK start/end. For
routes where 100 m segmentation is not possible, the caller creates coarser
segments and sets `segmente_100m = false` ("non segmenté à 100 m").
"""

import math

Point = tuple[float, float]  # (lon, lat)

EARTH_RADIUS_M = 6_371_008.8


def haversine_m(a: Point, b: Point) -> float:
    """Great-circle distance in metres between two (lon, lat) points."""
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def cumulative_distances(points: list[Point]) -> list[float]:
    """Distance from the start of the polyline to each vertex, in metres."""
    cumulative = [0.0]
    for previous, current in zip(points, points[1:], strict=False):
        cumulative.append(cumulative[-1] + haversine_m(previous, current))
    return cumulative


def polyline_length_m(points: list[Point]) -> float:
    """Total length of the polyline in metres."""
    return cumulative_distances(points)[-1]


def point_at_distance(points: list[Point], cumulative: list[float], distance: float) -> Point:
    """Point at `distance` metres from the polyline start (linear interpolation)."""
    if distance <= 0:
        return points[0]
    if distance >= cumulative[-1]:
        return points[-1]
    index = max(i for i, value in enumerate(cumulative) if value <= distance)
    segment_start = cumulative[index]
    segment_length = cumulative[index + 1] - segment_start
    if segment_length == 0:
        return points[index + 1]
    ratio = (distance - segment_start) / segment_length
    (lon1, lat1), (lon2, lat2) = points[index], points[index + 1]
    return lon1 + ratio * (lon2 - lon1), lat1 + ratio * (lat2 - lat1)


def slice_polyline(points: list[Point], start_m: float, end_m: float) -> list[Point]:
    """Part of the polyline between two distances, keeping intermediate vertices."""
    cumulative = cumulative_distances(points)
    result: list[Point] = [point_at_distance(points, cumulative, start_m)]
    for vertex, distance in zip(points, cumulative, strict=False):
        if start_m < distance < end_m:
            if haversine_m(result[-1], vertex) > 0.001:
                result.append(vertex)
    end_point = point_at_distance(points, cumulative, end_m)
    if haversine_m(result[-1], end_point) > 0.001:
        result.append(end_point)
    return result


def split_into_pieces(
    points: list[Point], piece_m: float, count: int, offset_m: float = 0.0
) -> list[list[Point]]:
    """Cut `count` pieces of `piece_m` metres, starting `offset_m` from the start."""
    pieces: list[list[Point]] = []
    for index in range(count):
        start = offset_m + index * piece_m
        pieces.append(slice_polyline(points, start, start + piece_m))
    return pieces


def piece_midpoint(points: list[Point], offset_m: float, piece_m: float) -> Point:
    """Middle point of a piece, used for demo speed-limit rules."""
    cumulative = cumulative_distances(points)
    return point_at_distance(points, cumulative, offset_m + piece_m / 2)


def pk_label(pk_metres: int) -> str:
    """Format a PK in metres as "452+100" (CR-13 vocabulary)."""
    return f"{pk_metres // 1000}+{pk_metres % 1000:03d}"
