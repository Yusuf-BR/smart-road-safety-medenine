"""Report categories, their iRAP attribute family and the privacy notice (CR-13).

The seven category keys are fixed by the specification. Each one maps to an iRAP
attribute family and to example catalogue ids; the mapping is used only to label
the alert raised by a validated report, never to modify an iRAP attribute
(CR-14). All user-facing texts are French.
"""

CATEGORIES = (
    {
        "key": "nids_de_poule",
        "label": "Nids-de-poule et dégradations",
        "famille_irap": "État de la chaussée, adhérence (Road condition, Skid resistance)",
        "ids_exemple": [71],
    },
    {
        "key": "signalisation",
        "label": "Signalisation et marquage",
        "famille_irap": "Signalisation et délinéation (Delineation), vitesse limite",
        "ids_exemple": [1, 8],
    },
    {
        "key": "obstacles",
        "label": "Obstacles sur la chaussée",
        "famille_irap": "Gravité des obstacles latéraux (Roadside severity)",
        "ids_exemple": [41, 42, 45, 46],
    },
    {
        "key": "danger_pieton",
        "label": "Danger pour les piétons",
        "famille_irap": "Traversées et cheminements piétons (Pedestrian crossing, Footpath)",
        "ids_exemple": [35, 54, 194],
    },
    {
        "key": "eclairage",
        "label": "Éclairage public",
        "famille_irap": "Éclairage public (Street lighting)",
        "ids_exemple": [75, 76],
    },
    {
        "key": "intersection",
        "label": "Intersection dangereuse",
        "famille_irap": "Type d'intersection (Intersection type), qualité de l'intersection",
        "ids_exemple": [11, 12, 20],
    },
    {
        "key": "autre_danger",
        "label": "Autre danger",
        "famille_irap": "À classer par le responsable lors de la validation",
        "ids_exemple": [],
    },
)

CATEGORY_KEYS = tuple(category["key"] for category in CATEGORIES)
CATEGORY_BY_KEY = {category["key"]: category for category in CATEGORIES}

# Privacy notice (Prompt 06, Part 3). French, shown before creating a report.
NOTICE = {
    "consentement": (
        "Votre consentement est requis : en créant un signalement, vous consentez "
        "au traitement de votre observation (catégorie, description, position et "
        "photo éventuelle) pour la sécurité routière dans le gouvernorat de "
        "Médenine."
    ),
    "avertissement_photos": (
        "Ne photographiez jamais de visages identifiables ni de plaques "
        "d'immatriculation."
    ),
    "loi": (
        "Ce traitement est conforme à la loi organique tunisienne n° 2004-63 "
        "relative à la protection des données personnelles."
    ),
    "donnees_minimales": (
        "Seules les données minimales nécessaires sont collectées : catégorie, "
        "description, position et photo optionnelle. Aucun nom, aucune plaque, "
        "aucun visage n'est requis."
    ),
}


def get_category(key: str) -> dict | None:
    """The category definition, or None for an unknown key."""
    return CATEGORY_BY_KEY.get(key)


def get_family(key: str) -> str:
    """The iRAP attribute family of a category, or a neutral fallback."""
    category = CATEGORY_BY_KEY.get(key)
    if category is None:
        return "À classer par le responsable lors de la validation"
    return category["famille_irap"]
