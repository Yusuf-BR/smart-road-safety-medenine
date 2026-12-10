"""DEMO segment attributes for rules RG-01..RG-12 (decision D2).

The numbers follow the report aggregates: about 96 % of fast curves have a
lateral obstacle, about 88 % of pedestrian-exposed stretches have no sidewalk,
41 fish-tail guardrail ends on RN1, the Tejra zone, T-junctions with a left turn
on RR108. A fixed random seed makes the result reproducible.

These attributes are demo data. They never change a Star Rating (CR-02).
"""

import random
from typing import Any

from app.seed import constants as C
from app.services.segmentation import haversine_m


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

    for segment in segments:
        urban = segment["vitesse_limite"] <= C.SPEED_LIMIT_URBAN
        # Pedestrian exposure proxy: 12 % of segments carry a crossing.
        traversee = round(rng.uniform(6.0, 16.0), 1) if rng.random() < 0.12 else None

        # Fast curves with a lateral obstacle: 96 % of segments above 80 km/h.
        fast_curve = segment["vitesse_v85"] > 80 and rng.random() < 0.96
        # Pedestrian without sidewalk above 40 km/h: 88 % of exposed stretches.
        sans_trottoir = bool(traversee) and segment["vitesse_v85"] > 40 and rng.random() < 0.88

        rows.append(
            {
                "segment_id": segment["id"],
                "obstacle_lateral_lt5m": fast_curve,
                "courbe_vitesse_gt80": fast_curve,
                "accotement_non_revetu": rng.random() < 0.30,
                "glissiere_queue_de_carpe": segment["id"] in glissiere_ids,
                "carrefour_T_tag_droite": segment["route_code"] == "RR108" and rng.random() < 0.35,
                "traversee_pieton_m": traversee,
                "pieton_sans_trottoir_gt40": sans_trottoir,
                "zone_urbaine_etroite": urban and rng.random() < 0.35,
                "marquage_degrade": rng.random() < 0.25,
                "passage_pieton_non_eclaire": bool(traversee) and rng.random() < 0.40,
                "route_3_voies_illisible": (
                    segment["route_code"] == "RN1"
                    and C.TEJRA_PK_START <= segment["pk_debut"] < C.TEJRA_PK_END
                ),
                "densite_accidents_fsi_km_an": densites.get(segment["id"], 0.0),
                "risque_collectif": round(rng.uniform(0.2, 0.6) + (0.2 if urban else 0.0), 3),
                "source_id": source_id,
            }
        )
    return rows


def distance_to_medenine(midpoint: tuple[float, float]) -> float:
    """Helper kept for tests and future rules: metres from Médenine."""
    return haversine_m(midpoint, C.MEDENINE)
