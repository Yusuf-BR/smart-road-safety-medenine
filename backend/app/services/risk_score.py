"""The transparent 0-100 decision-support score (CR-03, CR-04).

No machine learning and no prediction: the score is a weighted sum of six
explainable factors. A missing factor is removed, its weight is redistributed
over the available factors, and the result is flagged `donnees_incompletes`.
Every weight and threshold is passed in through `params` (CR-07).
"""

from dataclasses import dataclass

from app.services.classification import bounds_from_params, class_metadata
from app.services.risk_factors import (
    accident_density_factor,
    intersections_factor,
    obstacles_factor,
    reports_factor,
    speed_factor,
    stars_factor,
)
from app.services.speed import retained_speed

FORMULA_VERSION = "v1.0"

MENTION = "indicateur d'aide à la décision, non une probabilité d'accident"

# Nominal weight parameter key and French label of each factor, in display order.
FACTORS = (
    ("vitesse", "poids_vitesse", "Vitesse retenue (max(limite, V85))"),
    ("obstacles", "poids_obstacles_lateraux", "Obstacles latéraux / zone de sécurité 5 m"),
    (
        "occupants_inverses",
        "poids_etoiles_occupants_inversees",
        "Note occupants inversée (import, lecture seule)",
    ),
    ("accidents", "poids_densite_accidents_fsi", "Densité d'accidents F&SI"),
    ("intersections", "poids_intersections_pietons", "Intersections et exposition piétonne"),
    ("signalements", "poids_signalements_valides", "Signalements citoyens validés"),
)


@dataclass(frozen=True)
class RiskInputs:
    """Every raw input the score needs, already loaded from the database."""

    vitesse_limite: int | None = None
    vitesse_v85: int | None = None
    etoiles_occupant_avant: int | None = None
    densite_accidents_fsi_km_an: float | None = None
    nb_signalements_valides: int = 0
    obstacle_lateral_lt5m: bool | None = None
    glissiere_queue_de_carpe: bool | None = None
    courbe_vitesse_gt80: bool | None = None
    carrefour_t_tag_droite: bool | None = None
    traversee_pieton_m: float | None = None
    pieton_sans_trottoir_gt40: bool | None = None

    def retained(self) -> int | None:
        """Retained speed, max(limit, V85) (CR-05)."""
        return retained_speed(self.vitesse_limite, self.vitesse_v85)


def _factor(
    key: str,
    libelle: str,
    nominal: float,
    raw: float | int | None,
    normalised: float | None,
) -> dict:
    """Build one factor entry; the effective weight is filled in later."""
    return {
        "key": key,
        "libelle": libelle,
        "poids_nominal": nominal,
        "poids_effectif": 0.0,
        "valeur_brute": raw,
        "valeur_normalisee": None if normalised is None else round(normalised, 4),
        "contribution": 0.0,
        "statut": "manquant" if normalised is None else "utilise",
    }


def compute_score(inputs: RiskInputs, params: dict) -> dict:
    """Return the score plus a full, explainable breakdown of every factor."""
    retained = inputs.retained()
    entries = [
        _factor(
            "vitesse",
            FACTORS[0][2],
            float(params["poids_vitesse"]),
            retained,
            speed_factor(retained, params),
        ),
        _factor(
            "obstacles",
            FACTORS[1][2],
            float(params["poids_obstacles_lateraux"]),
            None,
            obstacles_factor(
                inputs.obstacle_lateral_lt5m,
                inputs.glissiere_queue_de_carpe,
                inputs.courbe_vitesse_gt80,
                params,
            ),
        ),
        _factor(
            "occupants_inverses",
            FACTORS[2][2],
            float(params["poids_etoiles_occupants_inversees"]),
            inputs.etoiles_occupant_avant,
            stars_factor(inputs.etoiles_occupant_avant),
        ),
        _factor(
            "accidents",
            FACTORS[3][2],
            float(params["poids_densite_accidents_fsi"]),
            inputs.densite_accidents_fsi_km_an,
            accident_density_factor(inputs.densite_accidents_fsi_km_an, params),
        ),
        _factor(
            "intersections",
            FACTORS[4][2],
            float(params["poids_intersections_pietons"]),
            None,
            intersections_factor(
                inputs.carrefour_t_tag_droite,
                inputs.pieton_sans_trottoir_gt40,
                inputs.traversee_pieton_m,
                params,
            ),
        ),
        _factor(
            "signalements",
            FACTORS[5][2],
            float(params["poids_signalements_valides"]),
            inputs.nb_signalements_valides,
            reports_factor(inputs.nb_signalements_valides, params),
        ),
    ]

    # Raw obstacle/intersection values: the sub-weight sum, for explainability.
    if entries[1]["statut"] == "utilise":
        entries[1]["valeur_brute"] = entries[1]["valeur_normalisee"]
    if entries[4]["statut"] == "utilise":
        entries[4]["valeur_brute"] = entries[4]["valeur_normalisee"]

    available = [entry for entry in entries if entry["statut"] == "utilise"]
    total_nominal = sum(entry["poids_nominal"] for entry in available)
    if total_nominal <= 0:
        return {
            "score": 0,
            "facteurs": entries,
            "version_formule": FORMULA_VERSION,
            "donnees_incompletes": True,
            "mention": MENTION,
            **class_metadata(0, bounds_from_params(params)),
        }

    for entry in available:
        entry["poids_effectif"] = round(entry["poids_nominal"] / total_nominal * 100, 2)
        # The effective weight is a percentage of 100 points, so the points
        # contributed are simply weight x normalised value.
        entry["contribution"] = round(
            entry["poids_effectif"] * entry["valeur_normalisee"], 2
        )

    total = sum(entry["contribution"] for entry in entries)
    score = int(round(total))
    score = max(0, min(100, score))
    incomplete = len(available) < len(entries)

    return {
        "score": score,
        "facteurs": entries,
        "version_formule": FORMULA_VERSION,
        "donnees_incompletes": incomplete,
        "mention": MENTION,
        **class_metadata(score, bounds_from_params(params)),
    }
