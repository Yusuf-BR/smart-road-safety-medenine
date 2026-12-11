"""Layers, legends and methodology notes (Prompt 05, CR-04, CR-06, CR-12, CR-13).

Every colour and every legend / banner sentence lives here or in
`classification.py`; routers never hard-code one. The two risk layers
(infrastructure density vs collective risk) carry their own thresholds, legends
and usage messages, so they can never be confused (CR-06).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Etoiles, Segment, SegmentAttribut, SourceDonnee
from app.services.classification import CLASSES, bounds_from_params, class_metadata
from app.services.risk_score import FORMULA_VERSION

LAYER_IDS = (
    "etoiles_occupant",
    "densite_risque",
    "risque_collectif",
    "vitesse_v85",
    "score_risque",
    "signalements",
    "interventions",
)

# Versioned parameter keys of the four class bounds of each numeric layer.
LAYER_BOUND_KEYS = {
    "densite_risque": (
        "borne_densite_1",
        "borne_densite_2",
        "borne_densite_3",
        "borne_densite_4",
    ),
    "risque_collectif": (
        "borne_collectif_1",
        "borne_collectif_2",
        "borne_collectif_3",
        "borne_collectif_4",
    ),
    "vitesse_v85": (
        "borne_vitesse_1",
        "borne_vitesse_2",
        "borne_vitesse_3",
        "borne_vitesse_4",
    ),
    "signalements": (
        "borne_signalements_1",
        "borne_signalements_2",
        "borne_signalements_3",
        "borne_signalements_4",
    ),
    "interventions": (
        "borne_interventions_1",
        "borne_interventions_2",
        "borne_interventions_3",
        "borne_interventions_4",
    ),
}

LAYER_TITLES = {
    "etoiles_occupant": "Star Rating des occupants (importé)",
    "densite_risque": "Densité de risque (infrastructure)",
    "risque_collectif": "Risque collectif (loi et sensibilisation)",
    "vitesse_v85": "Vitesse retenue",
    "score_risque": "Indicateur d'aide à la décision",
    "signalements": "Signalements citoyens",
    "interventions": "Interventions",
}

LAYER_DESCRIPTIONS = {
    "etoiles_occupant": (
        "Star Rating des occupants du véhicule, importé de VIDA. La plateforme "
        "ne le recalcule jamais (CR-02)."
    ),
    "densite_risque": (
        "Densité d'accidents mortels et graves par kilomètre et par an : volet "
        "infrastructure du risque."
    ),
    "risque_collectif": (
        "Niveau de risque collectif (comportement, application de la loi, "
        "sensibilisation), séparé de la densité infrastructure (CR-06)."
    ),
    "vitesse_v85": "Vitesse retenue = max(limite, V85), conforme à CR-05.",
    "score_risque": (
        "Indicateur interne 0–100 d'aide à la décision, jamais un Star Rating "
        "ni une probabilité d'accident (CR-03)."
    ),
    "signalements": (
        "Nombre de signalements citoyens par segment (observations de terrain). "
        "Un signalement ne modifie jamais les attributs iRAP (CR-14)."
    ),
    "interventions": (
        "Nombre d'interventions par segment, issues de recommandations validées "
        "(CR-11)."
    ),
}

LAYER_MESSAGES = {
    "etoiles_occupant": (
        "Star Ratings importés de VIDA : ils sont lus, jamais recalculés (CR-02)."
    ),
    "densite_risque": (
        "Couche infrastructure : la réponse pertinente est l'aménagement du "
        "tronçon par des contre-mesures iRAP."
    ),
    "risque_collectif": (
        "Couche comportementale : la réponse pertinente est l'application de la "
        "loi et la sensibilisation des usagers."
    ),
    "vitesse_v85": "Vitesse retenue = max(limite, V85) (CR-05).",
    "score_risque": (
        "Indicateur d'aide à la décision, non une probabilité d'accident (CR-03)."
    ),
    "signalements": (
        "Signalements citoyens : observations de terrain, sans modification des "
        "attributs iRAP (CR-14)."
    ),
    "interventions": (
        "Interventions : suivi des actions issues de recommandations validées "
        "(CR-11)."
    ),
}

# French labels of the five colours, per numeric layer (indices 1..5).
LAYER_LABELS = {
    "densite_risque": [
        "Densité faible",
        "Densité faible à modérée",
        "Densité modérée",
        "Densité élevée",
        "Densité très élevée",
    ],
    "risque_collectif": [
        "Risque collectif faible",
        "Risque collectif faible à modéré",
        "Risque collectif modéré",
        "Risque collectif élevé",
        "Risque collectif très élevé",
    ],
    "vitesse_v85": [
        "Vitesse faible",
        "Vitesse faible à modérée",
        "Vitesse modérée",
        "Vitesse élevée",
        "Vitesse très élevée",
    ],
    "signalements": [
        "1 signalement",
        "2 signalements",
        "3 signalements",
        "4 à 5 signalements",
        "plus de 5 signalements",
    ],
    "interventions": [
        "1 intervention",
        "2 interventions",
        "3 interventions",
        "4 interventions",
        "plus de 4 interventions",
    ],
}

LAYER_UNITS = {
    "densite_risque": "F&SI/km/an",
    "risque_collectif": "indice",
    "vitesse_v85": "km/h",
    "signalements": "signalement(s)",
    "interventions": "intervention(s)",
}

# CR-10, CR-12 and CR-03 texts exposed to the UI (Prompt 05, Part 3).
METHODOLOGY = {
    "bandeau_infrastructure": (
        "Cette plateforme couvre le volet infrastructure du Système Sûr."
    ),
    "note_sous_declaration": (
        "Les accidents sont sous-déclarés : les comptages officiels sous-estiment "
        "la réalité. C'est pourquoi la plateforme complète l'analyse réactive "
        "(accidents constatés) par une approche proactive fondée sur les "
        "caractéristiques de l'infrastructure, conformément à la démarche iRAP."
    ),
    "mention": "indicateur d'aide à la décision, non une probabilité d'accident",
}


def layer_bounds(layer_id: str, params: dict) -> tuple[float, ...]:
    """The four class boundaries of a numeric layer, read from parameters (CR-07)."""
    keys = LAYER_BOUND_KEYS[layer_id]
    return tuple(float(params[key]) for key in keys)


def _range_text(low: float | None, high: float | None, unit: str) -> str:
    """Human range for one legend item."""
    if low is None:
        return f"jusqu'à {high:g} {unit}"
    if high is None:
        return f"plus de {low:g} {unit}"
    return f"de {low:g} à {high:g} {unit}"


def build_legend(layer_id: str, params: dict) -> list[dict]:
    """Five legend items (colour + meaning) for one layer (CR-04, CR-06)."""
    if layer_id == "etoiles_occupant":
        # Decision D13: black = 1*, red = 2*, orange = 3*, yellow = 4*, green = 5*.
        items: list[dict] = []
        for index, meta in enumerate(CLASSES, start=1):
            stars = 6 - index
            suffix = "s" if stars > 1 else ""
            items.append(
                {
                    "classe_index": index,
                    "color": meta["color"],
                    "label": f"{stars} étoile{suffix}",
                    "meaning": (
                        f"{stars} étoile{suffix} : Star Rating importé de VIDA, "
                        "jamais recalculé (CR-02)"
                    ),
                }
            )
        return items

    if layer_id == "score_risque":
        bounds = bounds_from_params(params)
        items = []
        low: float | None = None
        for index, meta in enumerate(CLASSES, start=1):
            high = bounds[index - 1] if index - 1 < len(bounds) else None
            items.append(
                {
                    "classe_index": index,
                    "color": meta["color"],
                    "label": meta["label"],
                    "meaning": _range_text(low, high, "points"),
                }
            )
            low = high
        return items

    bounds = layer_bounds(layer_id, params)
    labels = LAYER_LABELS[layer_id]
    unit = LAYER_UNITS[layer_id]
    items = []
    low = None
    for index, meta in enumerate(CLASSES, start=1):
        high = bounds[index - 1] if index - 1 < len(bounds) else None
        items.append(
            {
                "classe_index": index,
                "color": meta["color"],
                "label": labels[index - 1],
                "meaning": _range_text(low, high, unit),
            }
        )
        low = high
    return items


def classify_layer(layer_id: str, value, params: dict) -> dict:
    """Class index (1..5 or "non_calcule"), French label and colour for a value."""
    if value is None:
        return {"classe": "non_calcule", "classe_label": "non calculé", "color": None}

    if layer_id == "etoiles_occupant":
        stars = int(value)
        index = 6 - stars
        meta = CLASSES[index - 1]
        suffix = "s" if stars > 1 else ""
        return {
            "classe": index,
            "classe_label": f"{stars} étoile{suffix}",
            "color": meta["color"],
        }

    if layer_id == "score_risque":
        meta = class_metadata(value, bounds_from_params(params))
        return {
            "classe": meta["classe_index"],
            "classe_label": meta["classe_label"],
            "color": meta["color"],
        }

    bounds = layer_bounds(layer_id, params)
    numeric = float(value)
    index = 5
    for position, bound in enumerate(bounds, start=1):
        if numeric <= bound:
            index = position
            break
    meta = CLASSES[index - 1]
    return {
        "classe": index,
        "classe_label": LAYER_LABELS[layer_id][index - 1],
        "color": meta["color"],
    }


def _source_payload(source: SourceDonnee | None, fallback_nom: str) -> dict:
    """A source object for a layer; demo flag derived from the label (CR-09)."""
    if source is None:
        return {"nom": fallback_nom, "date": None, "version": "1.0", "demo": True}
    return {
        "nom": source.nom,
        "date": source.date,
        "version": source.version,
        "demo": source.nom.startswith("DEMO"),
    }


def build_layer_catalog(session: Session, params: dict) -> list[dict]:
    """The seven layers with title, description, source, legend and message."""
    sources = {source.id: source for source in session.scalars(select(SourceDonnee))}
    star_source_id = session.scalar(select(Etoiles.source_id).limit(1))
    attribute_source_id = session.scalar(select(SegmentAttribut.source_id).limit(1))
    segment_source_id = session.scalar(select(Segment.source_id).limit(1))

    def _source_for(source_id: int | None) -> SourceDonnee | None:
        return sources.get(source_id) if source_id is not None else None

    source_by_layer = {
        "etoiles_occupant": _source_for(star_source_id),
        "densite_risque": _source_for(attribute_source_id),
        "risque_collectif": _source_for(attribute_source_id),
        "vitesse_v85": _source_for(segment_source_id),
        "score_risque": None,
        "signalements": None,
        "interventions": None,
    }

    items: list[dict] = []
    for layer_id in LAYER_IDS:
        if layer_id == "score_risque":
            source = {
                "nom": "Calcul interne (indicateur d'aide à la décision)",
                "date": None,
                "version": FORMULA_VERSION,
                "demo": True,
            }
        elif layer_id == "signalements":
            source = {
                "nom": "Signalements citoyens (module 3)",
                "date": None,
                "version": "1.0",
                "demo": False,
            }
        elif layer_id == "interventions":
            source = {
                "nom": "Interventions (module 5)",
                "date": None,
                "version": "1.0",
                "demo": False,
            }
        else:
            source = _source_payload(source_by_layer[layer_id], layer_id)
        items.append(
            {
                "id": layer_id,
                "nom": LAYER_TITLES[layer_id],
                "description": LAYER_DESCRIPTIONS[layer_id],
                "source": source,
                "legend": build_legend(layer_id, params),
                "message_usage": LAYER_MESSAGES[layer_id],
            }
        )
    return items
