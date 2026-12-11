"""The twelve transparent recommendation rules RG-01..RG-12.

A rule is a plain condition on imported attributes, with a fixed French
justification that quotes the real values. Each rule has one primary
countermeasure and a list of alternatives (iRAP catalogue ids, CR-08).

Costs are indicative estimates (AR-10). The BCR is never invented: it is the
report's programme BCR, reused through a fixed correspondence with Table 5 and
labelled "BCR de référence du rapport (correspondance à valider)" (AR-11).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RuleContext:
    """The plain data a rule needs, built from the segment and its attributes."""

    retained_speed: int | None = None
    v85: int | None = None
    obstacle_lateral_lt5m: bool = False
    courbe_vitesse_gt80: bool = False
    accotement_non_revetu: bool = False
    glissiere_queue_de_carpe: bool = False
    carrefour_T_tag_droite: bool = False
    traversee_pieton_m: float | None = None
    pieton_sans_trottoir_gt40: bool = False
    zone_urbaine_etroite: bool = False
    marquage_degrade: bool = False
    passage_pieton_non_eclaire: bool = False
    route_3_voies_illisible: bool = False


@dataclass(frozen=True)
class RuleHit:
    """One fired rule: its justification and its countermeasure ids."""

    regle: str
    justification: str
    contre_mesure_id: int | None
    alternatives: tuple[int, ...] = field(default_factory=tuple)


# Primary and alternative countermeasures per rule (iRAP catalogue ids).
RULE_COUNTERMEASURES = {
    "RG-01": (41, (42, 45, 46)),
    "RG-02": (45, (46,)),
    "RG-03": (8, (45, 46)),
    "RG-04": (47, (48, 171, 172)),
    "RG-05": (11, (12,)),
    "RG-06": (35, (194,)),
    "RG-07": (54, (55,)),
    "RG-08": (57, (56,)),
    "RG-09": (57, (56,)),
    "RG-10": (1, (8, 190)),
    "RG-11": (76, ()),
    "RG-12": (None, ()),
}


def _rg_03(context: RuleContext) -> bool:
    return context.courbe_vitesse_gt80 and context.obstacle_lateral_lt5m


def _rg_06(context: RuleContext) -> bool:
    return context.traversee_pieton_m is not None and context.traversee_pieton_m > 12


def _rg_08(context: RuleContext) -> bool:
    return (
        context.zone_urbaine_etroite
        and context.retained_speed is not None
        and context.retained_speed > 30
    )


def _rg_09(context: RuleContext, params: dict) -> bool:
    limit = float(params["limite_recommandee_bidirectionnelle"])
    return context.v85 is not None and context.v85 > limit


def _hit(regle: str, justification: str) -> RuleHit:
    primary, alternatives = RULE_COUNTERMEASURES[regle]
    return RuleHit(
        regle=regle,
        justification=justification,
        contre_mesure_id=primary,
        alternatives=alternatives,
    )


def evaluate_rules(context: RuleContext, params: dict) -> list[RuleHit]:
    """Return every rule that fires on the segment, in RG order."""
    hits: list[RuleHit] = []

    if context.obstacle_lateral_lt5m:
        hits.append(_hit("RG-01", "Obstacle latéral à moins de 5 m de la chaussée."))

    if context.glissiere_queue_de_carpe:
        hits.append(_hit("RG-02", "Extrémité de glissière en queue de carpe."))

    if _rg_03(context):
        hits.append(
            _hit(
                "RG-03",
                f"Courbe abordée à {context.v85} km/h, au-delà de 80 km/h, "
                "avec un obstacle latéral à moins de 5 m.",
            )
        )

    if context.accotement_non_revetu:
        hits.append(_hit("RG-04", "Accotement non revêtu."))

    if context.carrefour_T_tag_droite:
        hits.append(_hit("RG-05", "Carrefour en T avec tourne-à-gauche depuis la droite."))

    if _rg_06(context):
        hits.append(
            _hit(
                "RG-06",
                f"Traversée piétonne de {context.traversee_pieton_m:g} m, "
                "supérieure à 12 m.",
            )
        )

    if context.pieton_sans_trottoir_gt40:
        v85 = context.v85 if context.v85 is not None else "non mesurée"
        hits.append(
            _hit(
                "RG-07",
                f"Piétons exposés à V85 = {v85} km/h, au-delà de 40 km/h, "
                "sans trottoir.",
            )
        )

    if _rg_08(context):
        hits.append(
            _hit(
                "RG-08",
                f"Zone urbaine étroite, vitesse retenue {context.retained_speed} km/h, "
                "supérieure à 30 km/h.",
            )
        )

    if _rg_09(context, params):
        limit = float(params["limite_recommandee_bidirectionnelle"])
        hits.append(
            _hit(
                "RG-09",
                f"V85 = {context.v85} km/h, supérieure à la limite recommandée "
                f"de {limit:g} km/h sur une route bidirectionnelle.",
            )
        )

    if context.marquage_degrade:
        hits.append(_hit("RG-10", "Marquage au sol ou signalisation dégradé."))

    if context.passage_pieton_non_eclaire:
        hits.append(_hit("RG-11", "Passage piéton non éclairé."))

    if context.route_3_voies_illisible:
        hits.append(
            _hit(
                "RG-12",
                "Route à 3 voies illisible (zone de Tejra) : recommandation "
                "spécifique, non chiffrée.",
            )
        )

    return hits


# Catalogue id -> Table 5 line (rang). This is the fixed correspondence of AR-11.
BCR_TABLE5_RANG = {
    77: 12,   # Bandes rugueuses
    46: 9,    # Barrières côté conducteur
    45: 10,   # Barrières côté passager
    42: 2,    # Éliminer dangers accotement côté conducteur
    41: 3,    # Éliminer dangers accotement côté passager
    172: 13,  # Étanchéité bas-côté côté conducteur (> 1 m)
    171: 13,  # Étanchéité bas-côté côté conducteur
    48: 14,   # Étanchéité bas-côté côté passager (> 1 m)
    47: 14,   # Étanchéité bas-côté côté passager
    54: 5,    # Trottoir côté passager (adjacent)
    55: 5,    # Trottoir côté passager (à 3 m)
    20: 11,   # Rond-point
    11: 8,    # Voie de virage protégée
    12: 8,    # Voie de virage protégée
    13: 4,    # Tracé route et signalétique (intersection)
    34: 15,   # Qualité des dispositifs de passage piéton
    21: 1,    # Hachure centrale
}

BCR_LABEL = "BCR de référence du rapport (correspondance à valider)"


def reference_bcr(id_irap: int | None, plan_bcr_by_rang: dict[int, int]) -> int | None:
    """Report BCR of the Table 5 line linked to a catalogue id, else None."""
    if id_irap is None:
        return None
    rang = BCR_TABLE5_RANG.get(id_irap)
    if rang is None:
        return None
    return plan_bcr_by_rang.get(rang)


def is_qualified(bcr_value: int | float | None, params: dict) -> bool:
    """True when the BCR is strictly above the seeded threshold (2)."""
    if bcr_value is None:
        return False
    return bcr_value > float(params["seuil_bcr"])


def estimate_cost(
    longueur_m: float,
    unite: str | None,
    prix_ttc: float | None,
    nb_voies: int = 2,
) -> float | None:
    """Indicative cost: quantity (from the unit) x TTC unit price.

    km and chaussée.km use the segment length in km; Voie.km multiplies it by the
    default lane count; intersection and unité count 1. A null price, or a rule
    with no countermeasure, gives None (never 0).
    """
    if prix_ttc is None or unite is None:
        return None
    length_km = longueur_m / 1000
    if unite in ("km", "chaussée.km"):
        quantity = length_km
    elif unite == "Voie.km":
        quantity = length_km * nb_voies
    elif unite in ("intersection", "unité"):
        quantity = 1.0
    else:
        return None
    return round(quantity * float(prix_ttc), 2)
