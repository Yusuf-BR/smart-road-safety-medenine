"""Five risk classes and their colours (CR-04, D1).

The internal 0-100 score is classified into 1..5. The bounds are parameters
(20/40/60/80 by default), never a constant baked into the router.
Scores are rounded to an integer before classification.
"""

DEFAULT_BOUNDS: tuple[float, float, float, float] = (20, 40, 60, 80)

CLASSES = (
    {"key": "vert", "color": "#2E9E4F", "label": "faible"},
    {"key": "jaune", "color": "#F2D43D", "label": "faible à modéré"},
    {"key": "orange", "color": "#F28C28", "label": "modéré"},
    {"key": "rouge", "color": "#D62728", "label": "modéré à élevé"},
    {"key": "noir", "color": "#111111", "label": "élevé"},
)


def classify_score(
    score: float, bounds: tuple[float, ...] = DEFAULT_BOUNDS
) -> int:
    """Return the class index 1..5 (1 = green, 5 = black)."""
    value = round(score)
    for index, bound in enumerate(bounds, start=1):
        if value <= bound:
            return index
    return 5


def class_metadata(
    score: float, bounds: tuple[float, ...] = DEFAULT_BOUNDS
) -> dict:
    """Class index, colour key, colour and French label for a score."""
    index = classify_score(score, bounds)
    meta = CLASSES[index - 1]
    return {
        "classe_index": index,
        "classe": meta["key"],
        "classe_label": meta["label"],
        "color": meta["color"],
    }


def bounds_from_params(params: dict) -> tuple[float, ...]:
    """Read the four class bounds from versioned parameters (CR-07)."""
    keys = ("classe_borne_1", "classe_borne_2", "classe_borne_3", "classe_borne_4")
    return tuple(float(params[key]) for key in keys)
