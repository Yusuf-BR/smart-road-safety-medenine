"""CR-02 static guard: the platform never computes or rewrites a Star Rating.

Stars are imported data (VIDA). A service or router that defined a star
computation would violate CR-02, so this scan fails the suite if one appears.
"""

import re
from pathlib import Path

import app

APP_DIR = Path(app.__file__).parent

FORBIDDEN_NAMES = (
    "compute_star",
    "calculate_star",
    "calcul_star",
    "compute_etoile",
    "calcul_etoile",
    "compute_stars",
    "calculate_stars",
    "star_rating =",
)

# A function whose name mixes "compute/calcul" and "star/etoile".
FORBIDDEN_DEFINITION = re.compile(
    r"def\s+\w*(?:compute|calcul|calcule)\w*(?:star|etoile)", re.IGNORECASE
)


def _sources():
    for path in sorted(APP_DIR.rglob("*.py")):
        yield path, path.read_text(encoding="utf-8")


def test_no_source_computes_a_star_rating():
    offenders: list[str] = []
    for path, text in _sources():
        relative = path.relative_to(APP_DIR).as_posix()
        lowered = text.lower()
        for name in FORBIDDEN_NAMES:
            if name in lowered:
                offenders.append(f"{relative}: {name}")
        if FORBIDDEN_DEFINITION.search(text):
            offenders.append(f"{relative}: star-computation function")
    assert not offenders, offenders


def test_services_never_write_the_stars_table():
    """Only the seed creates star rows; services and routers read them (CR-02)."""
    for path, text in _sources():
        relative = path.relative_to(APP_DIR).as_posix()
        if relative.startswith(("services/", "api/")):
            assert "Etoiles(" not in text, relative
            assert "insert(Etoiles" not in text, relative
            assert "update(Etoiles" not in text, relative
