"""Read the countermeasure catalogue from Annex A (CR-08).

The CSV is the single source of the values: the seed never retypes them.
"""

import csv
from decimal import Decimal
from pathlib import Path

CSV_PATH = Path(__file__).parent / "data" / "catalogue_annex_a.csv"


def read_catalogue(path: Path = CSV_PATH) -> list[dict]:
    """Return one dict per catalogue row, prices as Decimal or None."""
    rows: list[dict] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            price = (raw["price_ttc_dt"] or "").strip()
            rows.append(
                {
                    "id_irap": int(raw["id_irap"]),
                    "libelle": raw["label"].strip(),
                    "unite": raw["unit"].strip(),
                    "duree_service": int(raw["service_life_years"]),
                    "cout_ttc": Decimal(price) if price else None,
                }
            )
    return rows
