"""Versioned parameters (CR-07).

A parameter is never updated in place. `set_parametre` inserts a new version
and writes one history row.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Historique, Parametre


def list_current(session: Session) -> list[Parametre]:
    """The current (highest version) row of every parameter, ordered by key."""
    rows = session.scalars(select(Parametre).order_by(Parametre.cle, Parametre.version))
    current: dict[str, Parametre] = {}
    for row in rows:
        current[row.cle] = row
    return [current[cle] for cle in sorted(current)]


def get_parametre(session: Session, cle: str) -> Parametre | None:
    """Current (highest version) row for a key, or None."""
    return session.scalars(
        select(Parametre).where(Parametre.cle == cle).order_by(Parametre.version.desc())
    ).first()


def get_valeur(session: Session, cle: str) -> str | None:
    """Current value for a key, or None."""
    row = get_parametre(session, cle)
    return row.valeur if row else None


def set_parametre(
    session: Session, cle: str, valeur: str | int | float, utilisateur_id: int | None = None
) -> Parametre:
    """Create a new version of a parameter and log it in `historique`."""
    current = get_parametre(session, cle)
    row = Parametre(
        cle=cle,
        valeur=str(valeur),
        version=1 if current is None else current.version + 1,
        modifie_par=utilisateur_id,
    )
    session.add(row)
    session.add(
        Historique(
            entite="parametre",
            identifiant=cle,
            ancienne_valeur=None if current is None else current.valeur,
            nouvelle_valeur=str(valeur),
            utilisateur_id=utilisateur_id,
        )
    )
    session.flush()
    return row
