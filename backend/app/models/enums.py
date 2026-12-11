"""Shared vocabulary for stored enums.

CR-13: the labels below are the glossary terms and must be used everywhere.
Enums are stored as VARCHAR plus a CHECK constraint (`native_enum=False` is not
used because the columns are plain strings, easier to read in psql).
"""

ROLES = ("admin", "responsable", "citoyen")

USAGERS = ("occupant", "motocycliste", "pieton", "cycliste")

PERIODES = ("avant", "apres")

STATUTS_SIGNALEMENT = ("en_attente", "valide", "rejete", "en_cours", "resolu")

CATEGORIES_SIGNALEMENT = (
    "nids_de_poule",
    "signalisation",
    "obstacles",
    "danger_pieton",
    "eclairage",
    "intersection",
    "autre_danger",
)

STATUTS_RECOMMANDATION = ("proposee", "validee", "rejetee")

STATUTS_INTERVENTION = ("a_planifier", "planifiee", "en_cours", "terminee")

PRIORITES_INTERVENTION = ("haute", "moyenne", "basse")


def sql_in(values: tuple[str, ...]) -> str:
    """Build a SQL `IN (...)` list for a CHECK constraint."""
    return "(" + ", ".join(f"'{value}'" for value in values) + ")"
