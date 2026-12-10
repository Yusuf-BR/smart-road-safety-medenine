"""Reference plan rows (Table 5) and their expected totals."""

from decimal import Decimal

from app.seed import constants as C


def reference_plan_rows(source_id: int) -> list[dict]:
    """The 15 lines of Table 5, with Decimal money values."""
    return [
        {
            "rang": rang,
            "libelle": libelle,
            "quantite": Decimal(quantite),
            "unite": unite,
            "fsi": fsi,
            "pv_benefice_dt": Decimal(pv),
            "cout_dt": Decimal(cout),
            "bcr": bcr,
            "source_id": source_id,
        }
        for rang, libelle, quantite, unite, fsi, pv, cout, bcr in C.REFERENCE_PLAN
    ]


def totals(rows: list[dict]) -> dict:
    """Sum cost, PV benefit and FSI over the plan lines."""
    return {
        "cout_dt": sum((row["cout_dt"] for row in rows), Decimal("0")),
        "pv_benefice_dt": sum((row["pv_benefice_dt"] for row in rows), Decimal("0")),
        "fsi": sum(row["fsi"] for row in rows),
    }


def bcr_global(rows: list[dict]) -> int:
    """Programme BCR: total PV benefit / total cost, rounded to the nearest integer."""
    total = totals(rows)
    ratio = total["pv_benefice_dt"] / total["cout_dt"]
    return int(ratio.quantize(Decimal("1")))
