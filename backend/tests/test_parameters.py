"""Parameter checks (CR-07): expected values, versioned, history on change."""

from app.models import Historique, Parametre
from app.seed import constants as C
from app.services.parametres import get_parametre, get_valeur, set_parametre
from sqlalchemy import func, select


def test_every_expected_parameter_is_seeded(seeded):
    for cle, valeur in C.PARAMETRES.items():
        row = get_parametre(seeded, cle)
        assert row is not None, cle
        assert row.valeur == valeur
        assert row.version == 1


def test_economic_values(seeded):
    assert get_valeur(seeded, "periode_analyse_annees") == "20"
    assert get_valeur(seeded, "taux_actualisation_pct") == "12"
    assert get_valeur(seeded, "valeur_vie_vol_dt") == "696500"
    assert get_valeur(seeded, "valeur_blesse_grave_vosi_dt") == "174125"
    assert get_valeur(seeded, "ratio_blesses_graves_par_deces") == "6"
    assert get_valeur(seeded, "seuil_bcr") == "2"


def test_score_weights_sum_to_100(seeded):
    weights = []
    for cle in C.PARAMETRES:
        if not cle.startswith("poids_"):
            continue
        value = get_valeur(seeded, cle)
        assert value is not None
        weights.append(int(value))
    assert sum(weights) == 100


def test_change_creates_a_new_version_and_a_history_row(seeded):
    set_parametre(seeded, "taux_actualisation_pct", "10")
    seeded.commit()

    row = get_parametre(seeded, "taux_actualisation_pct")
    assert row is not None
    assert row.version == 2
    assert row.valeur == "10"
    # The old version is still there (history is kept).
    versions = seeded.scalar(
        select(func.count())
        .select_from(Parametre)
        .where(Parametre.cle == "taux_actualisation_pct")
    )
    assert versions == 2

    # The journal also holds account rows from the seed; keep the parameter rows.
    history = seeded.scalars(
        select(Historique).where(Historique.entite == "parametre")
    ).all()
    assert len(history) == 1
    assert history[0].ancienne_valeur == "12"
    assert history[0].nouvelle_valeur == "10"
