"""Catalogue checks (CR-08): the database matches Annex A exactly."""

from sqlalchemy import select

from app.models import ContreMesure
from app.seed.catalogue import read_catalogue


def test_catalogue_has_33_rows(seeded):
    rows = seeded.scalars(select(ContreMesure)).all()
    assert len(rows) == 33


def test_catalogue_matches_csv(seeded):
    expected = read_catalogue()
    stored = {row.id_irap: row for row in seeded.scalars(select(ContreMesure))}

    assert set(stored) == {row["id_irap"] for row in expected}
    for row in expected:
        current = stored[row["id_irap"]]
        assert current.libelle == row["libelle"]
        assert current.unite == row["unite"]
        assert current.duree_service == row["duree_service"]
        assert current.cout_ttc == row["cout_ttc"], row["id_irap"]


def test_unpriced_countermeasure_has_null_price(seeded):
    item = seeded.scalars(select(ContreMesure).where(ContreMesure.id_irap == 56)).one()
    assert item.cout_ttc is None
