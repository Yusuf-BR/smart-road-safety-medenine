"""DEMO segment attributes for rules RG-01..RG-12 (decision D2, D12).

The numbers follow the report aggregates:

* about 96 % of fast curves (V85 above 80 km/h) carry a lateral obstacle;
* lateral obstacles also occur on straight sections, so the majority of the
  obstacle segments are not curves (D12);
* about 88 % of pedestrian-exposed stretches have no sidewalk;
* 41 fish-tail guardrail ends on RN1, the Tejra zone, T-junctions with a left
  turn on RR108.

A fixed random seed makes the result reproducible. These attributes are demo
data. They never change a Star Rating (CR-02).
"""

import random
from typing import Any

from app.seed import constants as C
from app.services.segmentation import haversine_m

# Share of segments above 80 km/h that are actually curves. Curves are the
# minority, so most obstacle segments are straights (D12).
FAST_CURVE_PROBABILITY = 0.30
OBSTACLE_ON_FAST_CURVE = 0.96

# Lateral obstacle probability on a straight section, per route. RN1 is the
# worst axis of the report, so its straights are the most obstructed.
OBSTACLE_ON_STRAIGHT = {"RN1": 0.85, "RN19": 0.70, "RL941": 0.45}
OBSTACLE_ON_STRAIGHT_DEFAULT = 0.30

# T-junction with a left turn from the right, per route.
CARREFOUR_PROBABILITY = {"RR108": 0.35, "RN1": 0.15, "RN19": 0.12}

# Worst-case profile of the Tejra hotspot (RN1 PK 467+400..468+400): 1 occupant
# star, high accident density, obstacles, pedestrian exposure, 3 unreadable
# lanes. It must produce black (class 5) segments.
TEJRA_TRAVERSEE_M = 14.0


def is_safe_stretch(segment: dict[str, Any]) -> bool:
    """True for the recently rebuilt low-risk stretch of RN1 (D12)."""
    return (
        segment["route_code"] == "RN1"
        and C.SAFE_PK_START <= segment["pk_debut"] < C.SAFE_PK_END
    )


def is_tejra(segment: dict[str, Any]) -> bool:
    """True for the Tejra hotspot segments of RN1."""
    return (
        segment["route_code"] == "RN1"
        and C.TEJRA_PK_START <= segment["pk_debut"] < C.TEJRA_PK_END
    )


def _glissiere_indexes(segment_count: int) -> set[int]:
    """Indexes that get a fish-tail guardrail end, exactly 41 on RN1."""
    step = max(1, segment_count // C.FISH_TAIL_GUARDRAILS_ON_RN1)
    return set(range(0, min(segment_count, step * C.FISH_TAIL_GUARDRAILS_ON_RN1), step))


def build_attributs(
    segments: list[dict[str, Any]],
    densites: dict[int, float],
    source_id: int,
    seed: int = 4242,
) -> list[dict[str, Any]]:
    """Return one `segment_attribut` row per segment."""
    rng = random.Random(seed)
    rows: list[dict[str, Any]] = []

    rn1 = [segment for segment in segments if segment["route_code"] == "RN1"]
    glissiere_ids = {
        rn1[index]["id"] for index in _glissiere_indexes(len(rn1))
    }
    # The Tejra hotspot also carries fish-tail guardrail ends. They replace an
    # equal number of other RN1 segments, so the total stays exactly 41.
    tejra_ids = {segment["id"] for segment in rn1 if is_tejra(segment)}
    if tejra_ids:
        others = [segment_id for segment_id in glissiere_ids if segment_id not in tejra_ids]
        slots = max(0, len(glissiere_ids) - len(tejra_ids))
        glissiere_ids = tejra_ids | set(others[:slots])

    for segment in segments:
        route_code = segment["route_code"]
        urban = segment["vitesse_limite"] <= C.SPEED_LIMIT_URBAN
        tejra = is_tejra(segment)
        safe = is_safe_stretch(segment)

        # Pedestrian exposure proxy: 12 % of segments carry a crossing.
        traversee = round(rng.uniform(6.0, 16.0), 1) if rng.random() < 0.12 else None

        # A fast curve is rare; 96 % of the fast curves carry a lateral obstacle.
        fast_curve = (
            segment["vitesse_v85"] > 80 and rng.random() < FAST_CURVE_PROBABILITY
        )
        if fast_curve:
            obstacle = rng.random() < OBSTACLE_ON_FAST_CURVE
        else:
            straight_probability = OBSTACLE_ON_STRAIGHT.get(
                route_code, OBSTACLE_ON_STRAIGHT_DEFAULT
            )
            obstacle = rng.random() < straight_probability

        # Pedestrian without sidewalk above 40 km/h: 88 % of exposed stretches.
        sans_trottoir = bool(traversee) and segment["vitesse_v85"] > 40 and rng.random() < 0.88

        carrefour = rng.random() < CARREFOUR_PROBABILITY.get(route_code, 0.0)

        if safe:
            obstacle = False
            fast_curve = False
            traversee = None
            sans_trottoir = False
            carrefour = False
        if tejra:
            obstacle = True
            fast_curve = True
            traversee = TEJRA_TRAVERSEE_M
            sans_trottoir = True
            carrefour = True

        rows.append(
            {
                "segment_id": segment["id"],
                "obstacle_lateral_lt5m": obstacle,
                "courbe_vitesse_gt80": fast_curve,
                "accotement_non_revetu": not safe and rng.random() < 0.30,
                "glissiere_queue_de_carpe": segment["id"] in glissiere_ids,

                "carrefour_T_tag_droite": carrefour,
                "traversee_pieton_m": traversee,
                "pieton_sans_trottoir_gt40": sans_trottoir,
                "zone_urbaine_etroite": tejra
                or (not safe and urban and rng.random() < 0.35),
                "marquage_degrade": tejra or (not safe and rng.random() < 0.25),
                "passage_pieton_non_eclaire": tejra
                or (not safe and bool(traversee) and rng.random() < 0.40),
                "route_3_voies_illisible": tejra,
                "densite_accidents_fsi_km_an": densites.get(segment["id"], 0.0),
                "risque_collectif": round(
                    rng.uniform(0.2, 0.6) + (0.2 if urban else 0.0) + (0.2 if tejra else 0.0),
                    3,
                ),
                "source_id": source_id,
            }
        )
    return rows


def distance_to_medenine(midpoint: tuple[float, float]) -> float:
    """Helper kept for tests and future rules: metres from Médenine."""
    return haversine_m(midpoint, C.MEDENINE)
