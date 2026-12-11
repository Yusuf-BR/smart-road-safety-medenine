"""The six risk factors, each normalised to 0..1 (module 4).

Every threshold and sub-weight comes from the versioned parameters, never from a
constant here. A factor whose data is not available returns None: the score then
redistributes its weight and the segment is flagged `donnees_incompletes`.

Stars are only read (CR-02). Nothing here computes or changes a Star Rating.
"""


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp `value` into [low, high]."""
    return max(low, min(high, value))


def speed_factor(retained: int | None, params: dict) -> float | None:
    """(retained - v_bas) / (v_haut - v_bas), clamped to 0..1."""
    if retained is None:
        return None
    low = float(params["v_bas"])
    high = float(params["v_haut"])
    if high <= low:
        return 1.0 if retained >= high else 0.0
    return clamp((retained - low) / (high - low))


def obstacles_factor(
    obstacle_lateral: bool | None,
    glissiere_queue_de_carpe: bool | None,
    courbe_vitesse_gt80: bool | None,
    params: dict,
) -> float | None:
    """Sum of the sub-weights of the true flags (0..1), None if no data at all."""
    flags = (obstacle_lateral, glissiere_queue_de_carpe, courbe_vitesse_gt80)
    if all(flag is None for flag in flags):
        return None
    total = 0.0
    if obstacle_lateral:
        total += float(params["sous_poids_obstacle_lateral"])
    if glissiere_queue_de_carpe:
        total += float(params["sous_poids_glissiere"])
    if courbe_vitesse_gt80:
        total += float(params["sous_poids_courbe"])
    return clamp(total)


def stars_factor(occupant_stars: int | None) -> float | None:
    """(5 - stars) / 4 from the imported `avant` occupant stars (read only)."""
    if occupant_stars is None:
        return None
    return clamp((5 - occupant_stars) / 4)


def accident_density_factor(density: float | None, params: dict) -> float | None:
    """min(density / cap_densite, 1)."""
    if density is None:
        return None
    cap = float(params["cap_densite"])
    if cap <= 0:
        return 1.0
    return clamp(density / cap)


def intersections_factor(
    carrefour_tag_droite: bool | None,
    pieton_sans_trottoir_gt40: bool | None,
    traversee_pieton_m: float | None,
    params: dict,
) -> float | None:
    """Weighted sum of the intersection and pedestrian flags (0..1)."""
    if (
        carrefour_tag_droite is None
        and pieton_sans_trottoir_gt40 is None
        and traversee_pieton_m is None
    ):
        return None
    total = 0.0
    if carrefour_tag_droite:
        total += float(params["sous_poids_carrefour"])
    if pieton_sans_trottoir_gt40:
        total += float(params["sous_poids_pieton_sans_trottoir"])
    if traversee_pieton_m is not None and traversee_pieton_m > 12:
        total += float(params["sous_poids_traversee_large"])
    return clamp(total)


def reports_factor(count: int, params: dict) -> float:
    """min(validated reports / cap_signalements, 1). Zero reports means 0."""
    cap = float(params["cap_signalements"])
    if cap <= 0:
        return 1.0 if count > 0 else 0.0
    return clamp(count / cap)
